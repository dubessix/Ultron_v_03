"""Isolated tests; no screenshots, external network, or real actions."""
import asyncio
import hashlib
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.security.pending_actions import get_pending_action_registry
from backend.app.tools.tool_registry import ToolRegistry
from backend.app.runtime_paths import TEST_ROOT


def run(coro):
    return asyncio.run(coro)


def test_project_list_canonical_and_filters_denied_roots(tmp_path):
    from backend.app.security.path_guard import available_project_roots

    config = {'project_roots': {'good': str(TEST_ROOT), 'bad/name': str(TEST_ROOT), 'unsafe': '/etc'}}
    with patch('backend.app.security.path_guard._load_security_config', return_value=config):
        projects = available_project_roots()
    assert any(p['project_id'] == 'good' and p['path'] == str(TEST_ROOT.resolve()) for p in projects)
    assert not any(p['project_id'] in {'bad/name', 'unsafe'} for p in projects)
    with TestClient(app) as client:
        assert isinstance(client.get('/api/projects').json()['projects'], list)


def test_combined_screenshot_request_never_captures():
    registry = ToolRegistry()
    tool = registry.get_tool('screenshot')
    capture = AsyncMock()
    with patch.object(tool, '_capture', capture):
        result = run(registry.execute_tool('screenshot', {'question': 'read my screen'}, session_id='s'))
    assert result['status'] == 'CONSENT_REQUIRED'
    capture.assert_not_awaited()


def test_capture_approval_is_forced_even_with_owner_approved():
    pending = get_pending_action_registry()
    pending.clear()
    registry = ToolRegistry()
    tool = registry.get_tool('screenshot')
    capture = AsyncMock()
    with patch.object(tool, '_capture', capture):
        result = run(registry.execute_tool('screenshot', {}, session_id='s', owner_approved=True))
    assert result['status'] == 'PENDING_CONFIRMATION'
    capture.assert_not_awaited()
    assert registry.discard_pending_action(result['confirmation_token'], 's')


def test_image_change_after_approval_never_reaches_provider():
    pending = get_pending_action_registry()
    pending.clear()
    path = TEST_ROOT / 'vision-dummy.png'
    path.write_bytes(b'original fake image')
    registry = ToolRegistry()
    provider = AsyncMock()
    orch = type('O', (), {'router': type('R', (), {'look_at_image': provider})()})()
    args = {'image_path': str(path), 'question': 'what is it'}
    with patch('backend.app.router.get_orchestrator', return_value=orch):
        requested = run(registry.execute_tool('screenshot', args, session_id='s', owner_approved=True))
        assert requested['status'] == 'PENDING_CONFIRMATION'
        assert requested['summary']['image_sha256'] == hashlib.sha256(b'original fake image').hexdigest()
        path.write_bytes(b'changed fake image')
        result = run(registry.execute_pending_action(requested['confirmation_token'], 's'))
    assert not result['success']
    assert 'changed after approval' in result['error']
    provider.assert_not_awaited()


def test_direct_tool_without_fingerprint_cannot_send_image():
    from backend.app.tools.pc_tools import ScreenshotTool

    path = TEST_ROOT / 'unapproved-dummy.png'
    path.write_bytes(b'fake image')
    provider = AsyncMock()
    orch = type('O', (), {'router': type('R', (), {'look_at_image': provider})()})()
    with patch('backend.app.router.get_orchestrator', return_value=orch):
        result = run(ScreenshotTool().execute(image_path=str(path), question='describe'))
    assert not result['success']
    provider.assert_not_awaited()


def test_invalid_project_roots_config_fails_closed():
    from backend.app.security.path_guard import available_project_roots, resolve_project_root

    with patch('backend.app.security.path_guard._load_security_config', return_value={'project_roots': 'bad'}):
        assert not resolve_project_root('personal')['safe']
        assert available_project_roots() == []


def test_approved_unchanged_image_sends_once_and_denial_sends_nothing():
    pending = get_pending_action_registry()
    pending.clear()
    path = TEST_ROOT / 'unchanged-fake.png'
    path.write_bytes(b'fake image bytes')
    registry = ToolRegistry()
    provider = AsyncMock(return_value='a dummy image')
    orch = type('O', (), {'router': type('R', (), {'look_at_image': provider})()})()
    args = {'image_path': str(path), 'question': 'describe'}
    with patch('backend.app.router.get_orchestrator', return_value=orch):
        rejected = run(registry.execute_tool('screenshot', args, session_id='s'))
        assert registry.discard_pending_action(rejected['confirmation_token'], 's')
        provider.assert_not_awaited()
        requested = run(registry.execute_tool('screenshot', args, session_id='s'))
        assert not run(registry.execute_pending_action(requested['confirmation_token'], 'other'))['success']
        result = run(registry.execute_pending_action(requested['confirmation_token'], 's'))
        duplicate = run(registry.execute_pending_action(requested['confirmation_token'], 's'))
    assert result['success'], result
    assert result['data']['seen'] == 'a dummy image'
    assert duplicate['status'] == 'ALREADY_DONE'
    provider.assert_awaited_once_with(b'fake image bytes', 'image/png', 'describe')


def test_image_swap_after_pre_execution_digest_still_never_sends():
    from backend.app.tools import pc_tools

    pending = get_pending_action_registry()
    pending.clear()
    path = TEST_ROOT / 'race-fake.png'
    path.write_bytes(b'initial')
    registry = ToolRegistry()
    provider = AsyncMock()
    orch = type('O', (), {'router': type('R', (), {'look_at_image': provider})()})()
    read = pc_tools.read_bounded_image
    calls = []

    def swapped(p):
        calls.append(p)
        if len(calls) == 3:  # tool read after registry's confirm-time fingerprint
            return b'swapped bytes'
        return read(p)

    with patch('backend.app.router.get_orchestrator', return_value=orch), \
         patch('backend.app.tools.pc_tools.read_bounded_image', side_effect=swapped):
        requested = run(registry.execute_tool('screenshot', {'image_path': str(path)}, session_id='s'))
        result = run(registry.execute_pending_action(requested['confirmation_token'], 's'))
    assert not result['success']
    assert 'Nothing was sent' in result['error']
    provider.assert_not_awaited()
