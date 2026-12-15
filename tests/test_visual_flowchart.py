"""AI flowchart endpoint tests: mocked provider, no network or real actions."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.router import api_router

app = FastAPI()
app.include_router(api_router)


def client_with_reply(reply):
    model = AsyncMock(return_value=reply)
    orchestrator = MagicMock()
    orchestrator.router.get_completions = model
    return TestClient(app), model, patch('backend.app.router.get_orchestrator', return_value=orchestrator)


@pytest.mark.parametrize('reply', [
    '{"steps": ["Plan", "Build", "Test"]}',
    '```json\n{"steps": ["Plan", "Build"]}\n```',
])
def test_flowchart_only_sends_explicit_description_to_mock_provider(reply):
    client, model, mocked = client_with_reply(reply)
    with mocked:
        response = client.post('/api/visual/flowchart', json={'description': 'Plan a dummy app'})
    assert response.status_code == 200
    assert response.json()['steps'][:2] == ['Plan', 'Build']
    assert model.await_count == 1
    assert model.await_args.args[1] == 'Plan a dummy app'
    assert 'Do not claim to have inspected files' in model.await_args.args[0]


@pytest.mark.parametrize('reply', [
    '[Offline] No real LLM provider is configured',
    'not JSON',
    '{"steps": ["one"]}',
    '{"steps": ["one", "two\\nthree"]}',
    '{"steps": ["one", 7]}',
    '{"steps": ["a", "' + ('x' * 81) + '"]}',
])
def test_flowchart_rejects_offline_or_invalid_output(reply):
    client, model, mocked = client_with_reply(reply)
    with mocked:
        result = client.post('/api/visual/flowchart', json={'description': 'Draw a dummy flow'})
    assert result.status_code in (502, 503)
    assert 'steps' not in result.json()
    assert model.await_count == 1


def test_empty_or_oversized_description_never_calls_provider():
    client, model, mocked = client_with_reply('{}')
    with mocked:
        assert client.post('/api/visual/flowchart', json={'description': '   '}).status_code == 422
        assert client.post('/api/visual/flowchart', json={'description': 'x' * 1001}).status_code == 422
    model.assert_not_awaited()


def test_provider_failure_does_not_expose_exception():
    client, model, mocked = client_with_reply('{}')
    model.side_effect = RuntimeError('private provider detail')
    with mocked:
        result = client.post('/api/visual/flowchart', json={'description': 'Draw a dummy flow'})
    assert result.status_code == 503
    assert 'private provider detail' not in result.text
