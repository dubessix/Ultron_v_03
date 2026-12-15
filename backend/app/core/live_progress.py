"""Session-tagged live tool progress, with bounded privacy-safe labels.

Fast steps are shown only; slow steps may be spoken once. Shared broadcasts
never include raw tool arguments or model-written preambles. Delivery is
best-effort, not an audit log or proof of task completion.
"""

from __future__ import annotations

import asyncio
import re
import time
from typing import Any, Optional

SLOW_SECONDS = 2.5
PREAMBLE_SECONDS = 1.0
_manager: Any = None


def set_manager(manager: Any) -> None:
    """main.py hands over its WebSocket manager at import time."""
    global _manager
    _manager = manager


async def publish(event: dict) -> None:
    if event.get("type") == "ultron_action_event":
        event = {**event, "schema_version": 1, "timestamp": time.time()}
        # Persistence is best effort and must never break or retry an action.
        try:
            from backend.app.core.action_history import record
            await asyncio.to_thread(record, event)
        except Exception:
            pass
    if _manager is None:
        return
    try:
        await _manager.broadcast("events", event)
    except Exception:
        pass


async def publish_claimed_action(action: Any, state: str, sequence: int) -> None:
    """Emit only metadata from an atomically claimed, previously bound approval."""
    if not isinstance(action, dict):
        return
    action_id = action.get("action_event_id")
    session_id, tool = action.get("session_id"), action.get("tool_id")
    if not all(isinstance(value, str) and value for value in (action_id, session_id, tool)):
        return
    await publish({"type": "ultron_action_event", "action_id": action_id,
                   "session_id": session_id, "tool": tool, "state": state, "sequence": sequence})


def _plain(value: Any, limit: int = 40) -> str:
    """Speakable words: last part of a path, no symbols, short."""
    text = str(value or "").strip()
    if re.search(r"[\\/]", text) and " " not in text.strip("\\/"):
        text = re.split(r"[\\/]+", text.rstrip("\\/"))[-1] or text
    text = re.sub(r"https?://(www\.)?", "", text)
    text = re.sub(r"[^\w\s.,'-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .,-")
    return text[:limit].rsplit(" ", 1)[0] if len(text) > limit else text


def line_for(tool_id: str, args: Optional[dict] = None) -> str:
    """One short line saying what Ultron is doing right now."""
    a = args or {}
    name = _plain(a.get("name") or a.get("which") or "")
    action = str(a.get("action") or "")
    lines = {
        "apps": {"open": f"Opening {name or 'the app'}", "close": f"Closing {name or 'the app'}",
                 "running": "Checking what is running"}.get(action, "Working with your apps"),
        "terminal_run": {"status": "Checking the job", "stop": "Stopping the job"}.get(
            str(a.get("mode") or ""), f"Running {_plain(a.get('command'), 36) or 'the command'}"),
        "find_files": f"Looking for {_plain(a.get('pattern')) or 'the files'}",
        "locate_path": f"Finding the {_plain(a.get('name')) or 'folder'} folder",
        "list_contents": f"Looking inside {_plain(a.get('folderpath')) or 'the folder'}",
        "file_read": f"Reading {_plain(a.get('filepath') or a.get('path')) or 'the file'}",
        "file_write": f"Writing {_plain(a.get('filepath') or a.get('path')) or 'the file'}",
        "file_actions": f"Opening {_plain(a.get('path')) or 'the file'}" if action == "open" else "Checking your files",
        "google_search": f"Searching the web for {_plain(a.get('query')) or 'that'}",
        "tavily_research": f"Researching {_plain(a.get('query')) or 'that'}",
        "news_search": "Getting the latest news",
        "weather_tool": "Checking the weather",
        "system_metrics": "Checking your PC",
        "open_url": f"Opening {_plain(a.get('url'), 30) or 'the page'}",
        "open_new_tab": f"Opening {_plain(a.get('url'), 30) or 'a new tab'}",
        "close_tab": f"Closing the {name} tab" if name and name != "current" else "Closing the tab",
        "browser_tabs": {"switch": f"Switching to {name}", "mute": "Muting the tab",
                         "unmute": "Unmuting the tab", "sleep": "Putting tabs to sleep to free memory",
                         "reopen": "Reopening the tab", "dedupe": "Closing duplicate tabs",
                         "history": f"Searching your history for {name}" if name and name != "current"
                         else "Searching your history"}.get(action, "Checking your tabs"),
        "read_current_page": "Reading the page",
        "browser_page": {"look": "Looking at the page", "scroll": "Scrolling",
                         "type": "Typing it in", "click": "Clicking it"}.get(action, "Working on the page"),
        "close_browser": "Closing the browser tabs",
        "download_file": f"Downloading {_plain(a.get('save_path')) or 'the file'}",
        "git_clone": "Cloning the repository",
        "git_status": "Checking git",
        "pause_music": "Pausing", "resume_music": "Resuming", "next_track": "Next track",
        "spotify_pause": "Pausing Spotify", "spotify_resume": "Resuming Spotify",
        "spotify_play": f"Playing {_plain(a.get('query')) or 'it'} on Spotify",
        "manage_reminder": "Setting the reminder" if action == "create" else "Checking your reminders",
        "manage_task": "Updating your tasks", "manage_calendar": "Checking your calendar",
        "pc_control": f"Setting {action}" if action else "Adjusting your PC",
        "screenshot": "Taking a screenshot",
        "routine": {"list": "Checking your routines", "preview": "Previewing the routine"}.get(
            action, f"Starting {_plain(a.get('name')) or 'the routine'}"),
        "create_folder": f"Creating {_plain(a.get('folderpath')) or 'the folder'}",
    }
    return lines.get(tool_id) or f"Working on it with {tool_id.replace('_', ' ')}"


def spoken_preamble(content: Any) -> Optional[str]:
    """The brain's own short words next to a tool call, if it wrote any."""
    text = re.sub(r"\s+", " ", str(content or "")).strip()
    if not text or len(text) > 160 or re.search(r"[{}\[\]<>`|\\/*#=_~]|https?:|www\.", text):
        return None  # paths, links, code or markup: the built plain line is used instead
    return text


class Step:
    """One generic request status, shown and spoken from the first moment.

    The owner asked not to be left in silence while Ultron works ("if he is
    searching, tell me"), so the activity line is spoken immediately instead of
    only after `SLOW_SECONDS`. The text stays generic and privacy-safe: no tool
    arguments, no model preamble.
    """

    def __init__(self, tool_id: str, args: Optional[dict], session_id: str, preamble: Optional[str] = None):
        # Broadcast listeners are not authenticated. Never put prompts, tool
        # arguments or model-written preambles into the shared progress stream.
        # The tool registry may still be checking or requesting approval.
        # Avoid implying that an action has already happened.
        self.text = {
            "apps": "Processing an app request",
            "terminal_run": "Processing a command request",
            "find_files": "Processing a file search",
            "file_read": "Processing a file read request",
            "file_write": "Processing a file change request",
            "google_search": "Processing a web search",
            "routine": "Processing a routine request",
        }.get(tool_id, "Processing a tool request")
        self.tool_id, self.session_id = tool_id, session_id
        self.preamble = None
        self._timer: Optional[asyncio.Task] = None

    async def start(self) -> "Step":
        # Narrate immediately: a fast tool (a web search, a file read) must not
        # leave the owner in silence. The line names the activity, never the
        # arguments (see __init__).
        await publish(self._event(self.text, speak=True))
        self._timer = asyncio.create_task(self._speak_if_still_going())
        return self

    async def _speak_if_still_going(self) -> None:
        try:
            await asyncio.sleep(SLOW_SECONDS)
            await publish(self._event(self.text, speak=True))
        except asyncio.CancelledError:
            pass

    def done(self) -> None:
        if self._timer is not None and not self._timer.done():
            self._timer.cancel()

    def _event(self, text: str, speak: bool) -> dict:
        return {"type": "ultron_progress", "text": text, "speak": speak,
                "tool": self.tool_id, "session_id": self.session_id}


def result_state(result: Any) -> str:
    """Classify only the tool call's reported outcome; never infer job completion."""
    if not isinstance(result, dict):
        return "unknown"
    status = str(result.get("status") or "").upper()
    if status == "PENDING_CONFIRMATION":
        return "awaiting_approval"
    data = result.get("data")
    if status in {"CANCELLED", "CANCELED"} or (isinstance(data, dict) and data.get("cancelled") is True):
        return "cancelled"
    error = str(result.get("error") or "").casefold()
    if status in {"UNKNOWN_OUTCOME", "ALREADY_DONE", "TIMEOUT", "TIMED_OUT", "DEADLINE_EXCEEDED"}:
        return "unknown"
    if any(marker in error for marker in ("timeouterror", "timeout", "timed out", "deadline exceeded", "executioncrash:")):
        return "unknown"
    if result.get("success") is True:
        return "reported_success"
    if result.get("success") is False:
        return "failed"
    return "unknown"
