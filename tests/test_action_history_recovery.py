"""Persistent action history is bounded, scoped, minimal, and not an approval log."""
import asyncio
import time
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.core import action_history, live_progress
from backend.app.database.db import get_db_connection
from backend.app.main import app


def event(session, action, state='running', sequence=1, tool='file_read'):
    return {'type': 'ultron_action_event', 'session_id': session, 'action_id': action,
            'state': state, 'sequence': sequence, 'tool': tool,
            'arguments': {'secret': 'never-store-this'}, 'confirmation_token': 'never-store-token'}


def test_only_minimal_metadata_is_persisted_and_replayed():
    session, action = str(uuid.uuid4()), str(uuid.uuid4())
    assert action_history.record(event(session, action))
    with get_db_connection() as conn:
        row = dict(conn.execute('SELECT * FROM action_history WHERE action_id = ?', (action,)).fetchone())
    assert 'never-store' not in str(row)
    assert action_history.history(session)[0]['state'] == 'unknown'
    action_history.record(event(session, action, 'reported_success', 2))
    action_history.record(event(session, action, 'running', 1))
    assert action_history.history(session)[0]['state'] == 'reported_success'
    assert action_history.history('not-the-same-session') == []


def test_approval_and_timeout_are_unknown_on_replay():
    session = str(uuid.uuid4())
    action_history.record(event(session, str(uuid.uuid4()), 'awaiting_approval', 2))
    assert action_history.history(session)[0]['state'] == 'unknown'


def test_conflicting_session_and_invalid_values_cannot_override():
    session, action = str(uuid.uuid4()), str(uuid.uuid4())
    action_history.record(event(session, action, 'reported_success', 2))
    action_history.record(event(str(uuid.uuid4()), action, 'failed', 3))
    assert action_history.history(session)[0]['state'] == 'reported_success'
    assert not action_history.record(event(session, str(uuid.uuid4()), 'success', 1))
    assert not action_history.record(event(session, str(uuid.uuid4()), 'running', 1, tool='command token'))


def test_retention_and_per_session_bound():
    session = str(uuid.uuid4())
    with patch.object(action_history, 'MAX_PER_SESSION', 3):
        for _ in range(5):
            action_history.record(event(session, str(uuid.uuid4())))
    with get_db_connection() as conn:
        assert conn.execute('SELECT count(*) FROM action_history WHERE session_id = ?', (session,)).fetchone()[0] == 3
        conn.execute('UPDATE action_history SET updated_at=? WHERE session_id=?', (time.time() - 800000, session))
        conn.commit()
    assert action_history.history(session) == []


def test_publish_does_not_fail_action_when_storage_unavailable():
    async def run():
        with patch('backend.app.core.action_history.record', side_effect=OSError('offline')):
            await live_progress.publish(event(str(uuid.uuid4()), str(uuid.uuid4())))
    asyncio.run(run())


def test_history_api_requires_valid_session_id():
    session = str(uuid.uuid4())
    action_history.record(event(session, str(uuid.uuid4()), 'reported_success', 2))
    with TestClient(app) as client:
        response = client.post('/api/actions/history', json={'session_id': session})
        assert response.status_code == 200
        assert response.json()['items'][0]['state'] == 'reported_success'
        assert client.post('/api/actions/history', json={'session_id': '../no'}).status_code == 422


def test_existing_version_one_database_migrates_without_losing_sessions(tmp_path):
    import sqlite3
    from backend.app.database.models import get_schema_version, initialize_database

    with sqlite3.connect(tmp_path / 'old.db') as conn:
        initialize_database(conn)
        conn.execute("INSERT INTO sessions (id) VALUES ('existing-session')")
        conn.execute('DROP TABLE action_history')
        conn.execute('PRAGMA user_version = 1')
        conn.commit()
        initialize_database(conn)
        assert get_schema_version(conn) == 2
        assert conn.execute("SELECT id FROM sessions WHERE id='existing-session'").fetchone()
        assert conn.execute("SELECT name FROM sqlite_master WHERE name='action_history'").fetchone()
