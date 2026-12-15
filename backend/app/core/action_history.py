"""Bounded, privacy-minimised last-reported tool-call states, not an audit log.

Only identifiers, tool name, state, sequence and timestamp are stored. Never
store tool arguments, model prose, confirmation tokens or user messages.
"""
from __future__ import annotations

import re
import time
from typing import Any

from backend.app.database.db import get_db_connection

STATES = frozenset({'running', 'awaiting_approval', 'reported_success', 'failed', 'cancelled', 'unknown'})
MAX_PER_SESSION = 100
RETENTION_SECONDS = 7 * 24 * 60 * 60
_SAFE_ID = re.compile(r'^[A-Za-z0-9_-]{1,128}$')
_SAFE_TOOL = re.compile(r'^[A-Za-z0-9_]{1,60}$')


def record(event: dict[str, Any]) -> bool:
    """Atomically advance one action; stale or mismatched events cannot overwrite it."""
    session, action, tool = event.get('session_id'), event.get('action_id'), event.get('tool')
    state, seq = event.get('state'), event.get('sequence')
    if not all(isinstance(v, str) and _SAFE_ID.fullmatch(v) for v in (session, action)):
        return False
    if not isinstance(tool, str) or not _SAFE_TOOL.fullmatch(tool):
        return False
    if not isinstance(state, str) or state not in STATES or type(seq) is not int or not 1 <= seq <= 100:
        return False
    now = time.time()
    with get_db_connection() as conn:
        conn.execute('''INSERT INTO action_history(action_id, session_id, tool_id, state, sequence, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(action_id) DO UPDATE SET
                          state=excluded.state, sequence=excluded.sequence, updated_at=excluded.updated_at
                        WHERE action_history.session_id=excluded.session_id
                          AND action_history.tool_id=excluded.tool_id
                          AND excluded.sequence > action_history.sequence''',
                     (action, session, tool, state, seq, now))
        # Enforce bounded per-session history and age retention without full-table scans.
        conn.execute('DELETE FROM action_history WHERE updated_at < ?', (now - RETENTION_SECONDS,))
        conn.execute('''DELETE FROM action_history WHERE session_id = ? AND action_id IN
                        (SELECT action_id FROM action_history WHERE session_id = ?
                         ORDER BY updated_at DESC, action_id DESC LIMIT -1 OFFSET ?)''',
                     (session, session, MAX_PER_SESSION))
        conn.commit()
    return True


def history(session_id: str, limit: int = 40) -> list[dict[str, Any]]:
    if not isinstance(session_id, str) or not _SAFE_ID.fullmatch(session_id):
        raise ValueError('Invalid session identifier')
    limit = max(1, min(int(limit), 40))
    with get_db_connection() as conn:
        rows = conn.execute('''SELECT action_id, tool_id, state, sequence, updated_at
                               FROM action_history WHERE session_id = ? AND updated_at >= ?
                               ORDER BY updated_at DESC, action_id DESC LIMIT ?''',
                            (session_id, time.time() - RETENTION_SECONDS, limit)).fetchall()
    # Last known in-flight/approval states are not proof of current status on replay.
    return [{**dict(row), 'state': 'unknown' if row['state'] in {'running', 'awaiting_approval'} else row['state']}
            for row in reversed(rows)]
