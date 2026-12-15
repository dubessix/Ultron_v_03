"""Cycle 5 (PH 5.3): Zora's daily picks — "Your World", rebuilt honestly.

Once a day she brings three short picks from what she REALLY knows here: the
last session's focus, the open tasks, and the important events. Each pick is
tappable in the UI and sends one chat line back to her. When the owner adds
API keys, she enriches the same ritual in chat with sourced web picks through
her normal tools — this module never invents and never fetches on its own.

Honesty rules: empty sources mean fewer picks; no sources at all means one
honest line instead of three fake cards. Offline works fully.
"""

from __future__ import annotations

import datetime
import re
from typing import Any, Optional

from backend.app.tools._realsearch import real_web_search

_COMMAND_WRAPPER = re.compile(
    r"^(?:please\s+)?(?:remember(?:\s+that)?|note\s+down|note|make\s+a\s+note(?:\s+that)?)\s+",
    re.IGNORECASE,
)

_IMPORTANT = frozenset({"exam", "deadline", "interview", "appointment"})


def _clean(value: Any, limit: int = 70) -> str:
    return " ".join(str(value or "").replace("_", " ").split()).strip(" .")[:limit]


def _as_local(value: Any) -> Optional[datetime.datetime]:
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        if len(text) == 10:
            day = datetime.date.fromisoformat(text)
            return datetime.datetime.combine(day, datetime.time(23, 59)).astimezone()
        parsed = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone() if parsed.tzinfo else parsed.astimezone()


def _memory_pick(conn, now: datetime.datetime) -> Optional[dict]:
    """Her first pick: what he was really on, from the session digest."""
    try:
        from backend.app.memory.session_summary import get_last_session_summary

        summary = get_last_session_summary(conn, "personal")
    except Exception:
        return None
    if not isinstance(summary, dict):
        return None
    latest = summary.get("latest") if isinstance(summary.get("latest"), dict) else {}
    last_at = _as_local(summary.get("last_activity_at") or latest.get("timestamp"))
    if last_at is None:
        return None
    gap_hours = (now - last_at).total_seconds() / 3600
    if not 0 <= gap_hours <= 72:
        return None
    for entry in reversed(summary.get("recent_focus") or []):
        text = entry.get("user") if isinstance(entry, dict) else str(entry)
        text = _clean(_COMMAND_WRAPPER.sub("", str(text or "")))
        if text:
            when = "earlier today" if last_at.date() == now.date() else "last time"
            return {"label": f"From {when}", "line": f"You were on {text}",
                    "topic": text, "source": "memory"}
    return None


def _task_pick(conn, now: datetime.datetime) -> Optional[dict]:
    """Her second pick: the one open thing that matters today."""
    end_of_day = now.replace(hour=23, minute=59, second=59)
    ranked: list[dict] = []
    try:
        rows = conn.execute(
            "SELECT title, priority, due_date FROM project_tasks WHERE status != 'done' LIMIT 200"
        ).fetchall()
    except Exception:
        return None
    rank = {"high": 0, "medium": 1, "low": 2}
    for row in rows:
        due = _as_local(row["due_date"])
        if due is not None and due <= end_of_day:
            ranked.append({"title": _clean(row["title"]), "due": due,
                           "order": (0 if due < now else 1, rank.get(row["priority"], 1), due)})
        elif due is None and (row["priority"] or "medium") == "high":
            ranked.append({"title": _clean(row["title"]), "due": None,
                           "order": (2, 0, end_of_day)})
    if not ranked:
        return None
    top = sorted(ranked, key=lambda t: t["order"])[0]
    line = f"{top['title']} is still open"
    if top["due"] is not None and top["due"] < now:
        line += " — it slipped past its time, no weight on it"
    return {"label": "On your plate", "line": line, "topic": top["title"], "source": "tasks"}


def _event_pick(conn, now: datetime.datetime) -> Optional[dict]:
    """Her third pick: the important thing coming up this week."""
    try:
        rows = conn.execute(
            "SELECT title, start_time, category FROM calendar_events LIMIT 500"
        ).fetchall()
    except Exception:
        return None
    soon: list[dict] = []
    for row in rows:
        if str(row["category"] or "") not in _IMPORTANT:
            continue
        start = _as_local(row["start_time"])
        if start is None:
            continue
        hours = (start - now).total_seconds() / 3600
        if 0 < hours <= 24 * 7:
            soon.append({"title": _clean(row["title"]), "start": start, "hours": hours})
    if not soon:
        return None
    first = sorted(soon, key=lambda e: e["start"])[0]
    when = f"in {first['hours'] / 24:.0f} day{'s' if first['hours'] >= 48 else ''}" \
        if first["hours"] >= 24 else f"in {max(1, int(first['hours']))} hour{'s' if first['hours'] >= 2 else ''}"
    return {"label": "Coming up", "line": f"{first['title']} is {when}", "topic": first["title"],
            "source": "events"}


def build_picks(now: Optional[datetime.datetime] = None, project_id: str = "personal") -> dict:
    """Three tappable picks from real local data; fewer when less is true."""
    from backend.app.database.db import get_db_connection

    now = now or datetime.datetime.now().astimezone()
    picks: list[dict] = []
    with get_db_connection() as conn:
        memory = _memory_pick(conn, now)
        if memory:
            picks.append(memory)
        task = _task_pick(conn, now)
        if task:
            picks.append(task)
        event = _event_pick(conn, now)
        if event:
            picks.append(event)
    if picks:
        return {"picks": picks[:3], "mode": "local", "generated_at": now.isoformat(),
                "note": None}
    return {"picks": [], "mode": "local", "generated_at": now.isoformat(),
            "note": "Nothing to pick from yet — talk to me and I will have things to bring up."}


# ---------------------------------------------------------------------------
# Phase 7: optional web picks and a bounded, off-by-default awareness note.
# Web picks need the internet and are opt-in; they never run automatically.
# "Awareness" here is a local, time/task-based note only. It does NOT capture
# the screen, window titles, camera or microphone.
# ---------------------------------------------------------------------------

_SETTINGS_KEY = "your_world_settings.v1"
_DEFAULT_SETTINGS = {"web_picks": False, "awareness": False}


def get_your_world_settings() -> dict:
    from backend.app.memory.persistent_memory import PersistentMemory

    data = dict(_DEFAULT_SETTINGS)
    try:
        raw = PersistentMemory().get(_SETTINGS_KEY)
        if raw:
            import json

            stored = json.loads(raw)
            if isinstance(stored, dict):
                for key in _DEFAULT_SETTINGS:
                    if isinstance(stored.get(key), bool):
                        data[key] = stored[key]
    except Exception:
        pass
    return data


def set_your_world_settings(patch: dict) -> dict:
    import json

    from backend.app.memory.persistent_memory import PersistentMemory

    if not isinstance(patch, dict):
        raise ValueError("settings must be an object.")
    unknown = set(patch) - set(_DEFAULT_SETTINGS)
    if unknown:
        raise ValueError("Unsupported setting: " + ", ".join(sorted(unknown)))
    for key, value in patch.items():
        if not isinstance(value, bool):
            raise ValueError(f"{key} must be true or false.")
    data = get_your_world_settings()
    data.update(patch)
    PersistentMemory().set(_SETTINGS_KEY, json.dumps(data, sort_keys=True))
    return data


def _interests(conn, project_id: str = "personal", limit: int = 2) -> list[str]:
    """Bounded topics from real local data; never raw messages."""
    found: list[str] = []
    try:
        rows = conn.execute(
            "SELECT title FROM project_tasks WHERE status != 'done' AND title IS NOT NULL LIMIT 20"
        ).fetchall()
        for row in rows:
            title = _clean(row["title"], 60)
            if title:
                found.append(title)
            if len(found) >= limit:
                return found
    except Exception:
        pass
    try:
        rows = conn.execute(
            "SELECT title FROM calendar_events WHERE title IS NOT NULL LIMIT 20"
        ).fetchall()
        for row in rows:
            title = _clean(row["title"], 60)
            if title and title not in found:
                found.append(title)
            if len(found) >= limit:
                break
    except Exception:
        pass
    return found[:limit]


async def build_web_picks(project_id: str = "personal", now=None) -> dict:
    """Opt-in: real web results for local interests. Returns sources, never invents."""
    from backend.app.database.db import get_db_connection

    now = now or datetime.datetime.now().astimezone()
    settings = get_your_world_settings()
    if not settings["web_picks"]:
        return {"picks": [], "mode": "disabled", "generated_at": now.isoformat(),
                "note": "Web picks are off. Turn them on in Settings to fetch real results from the open web."}
    interests: list[str] = []
    with get_db_connection() as conn:
        interests = _interests(conn, project_id)
    if not interests:
        return {"picks": [], "mode": "web", "generated_at": now.isoformat(),
                "note": "No local interest to search from yet — add a task or event."}
    picks: list[dict] = []
    for interest in interests:
        results = await real_web_search(interest, limit=2)
        for item in results[:2]:
            title = _clean(item.get("title"), 70)
            snippet = _clean(item.get("snippet"), 140)
            url = str(item.get("url") or "")[:300]
            if not title or not url:
                continue
            picks.append({"label": interest, "line": snippet or title, "topic": title,
                          "source": "web", "url": url})
        if len(picks) >= 3:
            break
    return {"picks": picks[:3], "mode": "web", "generated_at": now.isoformat(),
            "note": None if picks else "The web search returned nothing for these interests."}


def awareness_note(now=None, project_id: str = "personal") -> dict:
    """A bounded local note. Off unless enabled; never captures screen/audio."""
    now = now or datetime.datetime.now().astimezone()
    settings = get_your_world_settings()
    if not settings["awareness"]:
        return {"enabled": False, "note": None,
                "message": "Awareness is off. It stays off until you enable it; nothing is captured either way."}
    from backend.app.database.db import get_db_connection

    open_tasks = 0
    try:
        with get_db_connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS n FROM project_tasks WHERE status != 'done'").fetchone()
            open_tasks = int(row["n"] or 0)
    except Exception:
        pass
    hour = now.hour
    part = "morning" if hour < 12 else "afternoon" if hour < 18 else "evening"
    note = f"Good {part}. {open_tasks} open task{'s' if open_tasks != 1 else ''} on your plate."
    return {"enabled": True, "note": note, "message": "Local time and task count only; no screen, window or audio capture."}
