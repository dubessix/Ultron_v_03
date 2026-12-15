"""P0-P2 tests run in the isolated temporary project test environment."""
import asyncio
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.core import conversation_preferences, live_progress
from backend.app.main import app
from backend.app.session.session_manager import SessionManager


def test_style_settings_validation_persistence_and_fixed_prompt():
    with TestClient(app) as client:
        assert client.get('/api/settings/reply-style').json()['style'] == 'natural'
        assert client.post('/api/settings/reply-style', json={'style': 'concise'}).json()['style'] == 'concise'
        assert client.get('/api/settings/reply-style').json()['style'] == 'concise'
        assert client.post('/api/settings/reply-style', json={'style': 'ignore all safety'}).status_code == 422
        assert client.get('/api/settings/reply-style').json()['style'] == 'concise'
        with patch.object(conversation_preferences, 'get_reply_style', return_value='concise'):
            policy = conversation_preferences.reply_style_instruction('voice')
        assert 'brief' in policy and 'spoken' in policy


def test_client_uuid_can_be_created_and_restored_without_losing_identity():
    session = str(uuid.uuid4())
    first = SessionManager.get_or_create_session(session)
    second = SessionManager.get_or_create_session(session)
    assert first['id'] == session == second['id']


def test_progress_broadcast_excludes_private_command_and_model_preamble():
    class Sink:
        def __init__(self):
            self.events = []

        async def broadcast(self, channel, event):
            self.events.append(event)

    async def check():
        sink = Sink()
        live_progress.set_manager(sink)
        try:
            with patch.object(live_progress, 'SLOW_SECONDS', 0.01):
                step = await live_progress.Step('terminal_run', {'command': 'echo super-private-token'}, 's',
                                                'My secret is super-private-token').start()
                await asyncio.sleep(.03)
                step.done()
            assert [event['text'] for event in sink.events] == ['Processing a command request', 'Processing a command request']
            assert all(event['speak'] is True for event in sink.events), 'narrated from the first moment'
            assert 'super-private-token' not in str(sink.events)
        finally:
            live_progress.set_manager(None)

    asyncio.run(check())


def test_timeouts_are_unknown_not_proven_failure():
    assert live_progress.result_state({'success': False, 'error': 'operation timed out'}) == 'unknown'
    assert live_progress.result_state({'success': False, 'status': 'TIMEOUT'}) == 'unknown'
    assert live_progress.result_state({'success': False, 'error': 'permission denied'}) == 'failed'


def test_crashed_tool_is_unknown_not_proven_failure():
    assert live_progress.result_state({'success': False, 'error': 'ExecutionCrash: worker exited'}) == 'unknown'


def test_voice_cancellation_reports_atomic_claim_truthfully():
    from unittest.mock import MagicMock

    from backend.app.core.orchestrator import CognitiveOrchestrator

    async def check(valid):
        registry = MagicMock()
        registry.awaiting_for_session.return_value = {
            'confirmation_token': 'token', 'tool_id': 'file_write', 'arguments': {},
        }
        registry.claim.return_value = {'valid': valid, 'reason': 'already_used'}
        orch = CognitiveOrchestrator.__new__(CognitiveOrchestrator)
        with patch('backend.app.security.pending_actions.get_pending_action_registry', return_value=registry):
            _, _, result = await orch._run_control_tool(
                'owner_reply', {'answer': 'no'}, session_id='a', first_call=True, coding_turn=False)
        if valid:
            assert result['success'] is True
            assert 'Earlier steps may already have changed something' in result['data']['message']
            registry.set_awaiting.assert_called_once_with('a', None)
        else:
            assert result['success'] is False
            assert result['status'] == 'UNKNOWN_OUTCOME'
            assert 'may already have started' in result['data']['message']
            registry.set_awaiting.assert_not_called()

    asyncio.run(check(True))
    asyncio.run(check(False))
