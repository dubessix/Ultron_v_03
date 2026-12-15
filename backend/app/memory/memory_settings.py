"""Owner-controlled memory behaviour: pause, automatic learning and retention.

Stored as one bounded JSON value in the existing persistent-metadata table so it
survives restarts and stays project-independent.  This is an *enforcement* point
for automatic learning only: an explicit ``remember`` from the owner or the AI
still works, because the owner asked for it in that moment.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from backend.app.memory.persistent_memory import PersistentMemory

_KEY = "memory_settings.v1"
DEFAULTS: Dict[str, Any] = {
    "paused": False,
    "auto_learn": True,
    "retention_days": 0,  # 0 = keep forever
}
MAX_RETENTION_DAYS = 3650
_PRUNE_SCAN_LIMIT = 2000


def get_memory_settings() -> Dict[str, Any]:
    """Return a validated copy of the memory settings."""
    raw: Optional[str] = None
    try:
        raw = PersistentMemory().get(_KEY)
    except Exception:
        raw = None
    data = dict(DEFAULTS)
    if raw:
        try:
            stored = json.loads(raw)
            if isinstance(stored, dict):
                for key in DEFAULTS:
                    if key in stored:
                        data[key] = stored[key]
        except (ValueError, TypeError):
            pass
    return _validated(data)


def set_memory_settings(patch: Dict[str, Any]) -> Dict[str, Any]:
    """Merge a partial patch, validate, persist atomically and return the result."""
    if not isinstance(patch, dict):
        raise ValueError("memory settings must be an object.")
    unknown = set(patch) - set(DEFAULTS)
    if unknown:
        raise ValueError("Unsupported memory setting: " + ", ".join(sorted(unknown)))
    data = get_memory_settings()
    data.update(patch)
    data = _validated(data)
    PersistentMemory().set(_KEY, json.dumps(data, sort_keys=True))
    return data


def _validated(data: Dict[str, Any]) -> Dict[str, Any]:
    paused = data.get("paused")
    auto_learn = data.get("auto_learn")
    if not isinstance(paused, bool) or not isinstance(auto_learn, bool):
        raise ValueError("paused and auto_learn must be true or false.")
    try:
        retention = int(data.get("retention_days") or 0)
    except (TypeError, ValueError):
        raise ValueError("retention_days must be a whole number of days.")
    if retention < 0 or retention > MAX_RETENTION_DAYS:
        raise ValueError(f"retention_days must be between 0 and {MAX_RETENTION_DAYS}.")
    return {"paused": paused, "auto_learn": auto_learn, "retention_days": retention}


def automatic_learning_allowed() -> bool:
    """True only when automatic episodic learning may run for a turn."""
    settings = get_memory_settings()
    return (not settings["paused"]) and settings["auto_learn"]


def _row_created(row: Dict[str, Any]) -> Optional[datetime]:
    metadata = row.get("metadata") or {}
    value = metadata.get("created_at") or row.get("created_at")
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def prune_expired_memories(project_id: Optional[str] = None) -> int:
    """Delete automatic memories older than the retention window.

    Explicit owner facts and critical memories are never removed by retention.
    Returns the number of deleted rows.  Bounded scan; never loads the whole
    table into memory.
    """
    settings = get_memory_settings()
    days = settings["retention_days"]
    if days <= 0:
        return 0
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    from backend.app.memory.vector_store import VectorStore

    rows = VectorStore().list_recent_memories(limit=_PRUNE_SCAN_LIMIT, project_id=project_id)
    deleted = 0
    for row in rows:
        metadata = row.get("metadata") or {}
        if str(metadata.get("kind") or "") == "explicit":
            continue
        if str(metadata.get("importance") or "") == "critical":
            continue
        created = _row_created(row)
        if created is None or created >= cutoff:
            continue
        if VectorStore().delete_vector_memory(str(row.get("id"))):
            deleted += 1
    return deleted
