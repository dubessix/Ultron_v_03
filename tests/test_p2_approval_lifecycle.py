"""Native approval lifecycle correlation, without storing or broadcasting secrets."""
from __future__ import annotations

import asyncio
import uuid
from unittest.mock import AsyncMock, patch

from backend.app.core import live_progress
from backend.app.security.pending_actions import PendingActionRegistry
from backend.app.tools.tool_registry import ToolRegistry


def _pending():
    registry = PendingActionRegistry()
    token = registry.create('file_write', 'session_a', {'content': 'PRIVATE_CONTENT'})['confirmation_token']
    action_id = str(uuid.uuid4())
    assert registry.bind_action_event(token, 'session_a', 'file_write', action_id)
    return registry, token, action_id


def test_binding_checks_session_tool_and_persists_without_broadcasting_token(tmp_path):
    path = tmp_path / 'pending.json'
    with patch.object(PendingActionRegistry, '_store_path', staticmethod(lambda: path)):
        registry = PendingActionRegistry(persist=True)
        token = registry.create('file_write', 'session_a', {'content': 'secret'})['confirmation_token']
        action_id = str(uuid.uuid4())
        assert not registry.bind_action_event(token, 'session_b', 'file_write', action_id)
        assert not registry.bind_action_event(token, 'session_a', 'terminal_run', action_id)
        assert not registry.bind_action_event(token, 'session_a', 'file_write', 'not-a-uuid')
        assert registry.bind_action_event(token, 'session_a', 'file_write', action_id)
        assert not registry.bind_action_event(token, 'session_a', 'file_write', str(uuid.uuid4()))
        after_restart = PendingActionRegistry(persist=True)
        claim = after_restart.claim(token, 'session_a')
        assert claim['action']['action_event_id'] == action_id


def test_approved_action_emits_correlated_states_without_secrets():
    async def run():
        pending, token, action = _pending()
        tool = ToolRegistry.__new__(ToolRegistry)
        tool.execute_tool = AsyncMock(return_value={'success': True, 'data': {}})
        published = AsyncMock()
        with patch('backend.app.tools.tool_registry.get_pending_action_registry', return_value=pending), \
             patch.object(live_progress, 'publish', published), \
             patch('backend.app.core.trust_rules.note_approval', return_value=None):
            result = await tool.execute_pending_action(token, 'session_a')
            assert result['success'] is True
            duplicate = await tool.execute_pending_action(token, 'session_a')
            assert duplicate['status'] == 'ALREADY_DONE'
        events = [call.args[0] for call in published.await_args_list]
        assert [(x['action_id'], x['state'], x['sequence']) for x in events] == [
            (action, 'running', 3), (action, 'reported_success', 4)]
        assert token not in str(events)
        assert 'PRIVATE_CONTENT' not in str(events)
        assert all(x['session_id'] == 'session_a' for x in events)
        tool.execute_tool.assert_awaited_once()
    asyncio.run(run())


def test_denial_and_wrong_session_never_execute_or_falsely_cancel():
    async def run():
        pending, token, action = _pending()
        tool = ToolRegistry.__new__(ToolRegistry)
        published = AsyncMock()
        with patch('backend.app.tools.tool_registry.get_pending_action_registry', return_value=pending), \
             patch.object(live_progress, 'publish', published):
            assert not await tool.discard_pending_action_with_event(token, 'session_b')
            assert published.await_count == 0
            assert await tool.discard_pending_action_with_event(token, 'session_a')
            assert not await tool.discard_pending_action_with_event(token, 'session_a')
        events = [call.args[0] for call in published.await_args_list]
        assert len(events) == 1
        assert (events[0]['action_id'], events[0]['state'], events[0]['sequence']) == (action, 'cancelled', 3)
        assert token not in str(events)
    asyncio.run(run())


def test_uncertain_execution_outcomes_are_not_reported_as_failure_or_success():
    async def run():
        pending, token, _ = _pending()
        tool = ToolRegistry.__new__(ToolRegistry)
        tool.execute_tool = AsyncMock(return_value={'success': False, 'error': 'TimeoutError: timed out'})
        published = AsyncMock()
        with patch('backend.app.tools.tool_registry.get_pending_action_registry', return_value=pending), \
             patch.object(live_progress, 'publish', published):
            await tool.execute_pending_action(token, 'session_a')
        assert [call.args[0]['state'] for call in published.await_args_list] == ['running', 'unknown']
    asyncio.run(run())


def test_unbound_old_approvals_still_work_without_inventing_events():
    async def run():
        pending = PendingActionRegistry()
        token = pending.create('file_write', 'session_a', {})['confirmation_token']
        tool = ToolRegistry.__new__(ToolRegistry)
        tool.execute_tool = AsyncMock(return_value={'success': True, 'data': {}})
        published = AsyncMock()
        with patch('backend.app.tools.tool_registry.get_pending_action_registry', return_value=pending), \
             patch.object(live_progress, 'publish', published), \
             patch('backend.app.core.trust_rules.note_approval', return_value=None):
            assert (await tool.execute_pending_action(token, 'session_a'))['success']
        published.assert_not_awaited()
    asyncio.run(run())


def test_binding_storage_failure_does_not_authorize_or_consume_pending_action():
    pending = PendingActionRegistry()
    token = pending.create('file_write', 'session_a', {})['confirmation_token']
    with patch.object(pending, '_save_locked', return_value=False):
        assert not pending.bind_action_event(token, 'session_a', 'file_write', str(uuid.uuid4()))
    claimed = pending.claim(token, 'session_a')
    assert claimed['valid']
    assert 'action_event_id' not in claimed['action']


def test_crash_after_claim_is_unknown_and_not_retried():
    async def run():
        import pytest

        pending, token, _ = _pending()
        tool = ToolRegistry.__new__(ToolRegistry)
        tool.execute_tool = AsyncMock(side_effect=RuntimeError('worker crashed'))
        published = AsyncMock()
        with patch('backend.app.tools.tool_registry.get_pending_action_registry', return_value=pending), \
             patch.object(live_progress, 'publish', published):
            with pytest.raises(RuntimeError):
                await tool.execute_pending_action(token, 'session_a')
            again = await tool.execute_pending_action(token, 'session_a')
        assert again['status'] == 'ALREADY_DONE'
        assert [call.args[0]['state'] for call in published.await_args_list] == ['running', 'unknown']
        tool.execute_tool.assert_awaited_once()
    asyncio.run(run())
