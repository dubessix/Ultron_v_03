from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.core import conversation_preferences, live_progress
from backend.app.main import app


def test_reply_preference_round_trip_and_validation():
    with TestClient(app) as client:
        assert client.get('/api/settings/ultron-language').json()['language'] == 'auto'
        response = client.post('/api/settings/ultron-language', json={'language': 'hinglish'})
        assert response.status_code == 200
        assert client.get('/api/settings/ultron-language').json()['language'] == 'hinglish'
        assert client.post('/api/settings/ultron-language', json={'language': 'arbitrary instruction'}).status_code == 422
        assert client.get('/api/settings/ultron-language').json()['language'] == 'hinglish'


def test_ultron_instructions_are_fixed_and_zora_prompt_unchanged():
    from backend.app.personalities.base_personality import UltronPersonality, ZoraPersonality
    with patch.object(conversation_preferences, 'get_reply_language', return_value='auto'):
        policy = conversation_preferences.ultron_language_instruction()
        assert 'Hindi' in policy and 'Hinglish' in policy
    assert 'owner\'s Ultron reply-language setting' in UltronPersonality().get_system_prompt('')
    assert '[ULTRON_REPLY_LANGUAGE]' not in ZoraPersonality().get_system_prompt('')


def test_tool_outcome_does_not_fabricate_success():
    assert live_progress.result_state({'status': 'PENDING_CONFIRMATION', 'success': False}) == 'awaiting_approval'
    assert live_progress.result_state({'success': True}) == 'reported_success'
    assert live_progress.result_state({'success': False, 'error': 'failure'}) == 'failed'
    assert live_progress.result_state({'success': False, 'error': 'TimeoutError'}) == 'unknown'
    assert live_progress.result_state({'success': False, 'data': {'cancelled': True}}) == 'cancelled'
    assert live_progress.result_state({'success': True, 'data': []}) == 'reported_success'
    assert live_progress.result_state({}) == 'unknown'


def test_agent_publishes_truthful_correlated_events():
    import asyncio
    from backend.app.core.orchestrator import CognitiveOrchestrator

    class Manager:
        def __init__(self):
            self.events = []

        async def broadcast(self, channel, event):
            self.events.append(event)

    async def run():
        manager = Manager()
        live_progress.set_manager(manager)
        try:
            orchestrator = CognitiveOrchestrator.__new__(CognitiveOrchestrator)
            orchestrator.max_agent_steps = orchestrator.max_coding_steps = 5
            orchestrator._dispatch_log = lambda *args, **kwargs: None
            orchestrator._remember_folders = lambda *args, **kwargs: None

            async def execute(call, **kwargs):
                return call['arguments'], {'success': False, 'status': 'PENDING_CONFIRMATION',
                                           'confirmation_token': 'private-token', 'message': 'Approve?'}

            orchestrator._execute_native_agent_call = execute
            await orchestrator._run_native_agent_loop(
                {'content': '', 'tool_calls': [{'id': 'one', 'name': 'file_write',
                                                'arguments': {'content': 'private-content'}}]},
                system_prompt='s', user_prompt='write', tools=[], session_id='session-one',
                project_id='personal', project_root=None, coding_turn=False, provider_for_turn='groq')
            events = [e for e in manager.events if e['type'] == 'ultron_action_event']
            assert [e['state'] for e in events] == ['running', 'awaiting_approval']
            assert events[0]['action_id'] == events[1]['action_id']
            assert all(e['session_id'] == 'session-one' for e in events)
            assert 'private-content' not in str(events) and 'private-token' not in str(events)
        finally:
            live_progress.set_manager(None)

    asyncio.run(run())
