import asyncio
import json
from unittest.mock import patch

import pytest
from pydantic import BaseModel

from backend.app.tools.routine_tool import RoutineTool
from desktop.companion_client import CompanionClient


class Args(BaseModel):
    value: str = ""


class Tool:
    args_model = Args

    def permission_for_arguments(self, args):
        return 2 if args.get("value") == "danger" else 1


class Registry:
    def get_tool(self, name):
        return Tool() if name == "example" else None


def test_preview_selects_same_applicable_steps_as_runner_without_execution(monkeypatch):
    import backend.app.tools.routine_tool as routine
    import backend.app.tools.tool_registry as registry

    monkeypatch.setattr(registry, "ToolRegistry", Registry)
    monkeypatch.setattr(routine, "last_project", lambda: "/tmp/project")
    monkeypatch.setattr(routine, "_for_this_os", lambda step: step.get("os") != "other")
    steps = [{"os": "other", "tool": "example"}] * 20 + [
        {"tool": "example", "say": "low", "args": {"value": "private-value"}},
        {"tool": "example", "say": "approval", "args": {"value": "danger"}},
        {"tool": "routine"},
        {"tool": "missing"},
        {"tool": "example", "args": "invalid"},
    ]
    result = RoutineTool._preview("demo", steps)
    assert [s["status"] for s in result["data"]["steps"]] == [
        "may_run",
        "requires_approval_or_skipped",
        "blocked",
        "unavailable",
        "invalid",
    ]
    assert result["data"]["ignored_steps"] == 20
    assert "private-value" not in json.dumps(result)
    assert not result["data"]["truncated"]
    assert RoutineTool._preview("long", [{"tool": "example"}] * 21)["data"]["truncated"]


def test_preview_action_never_calls_run(monkeypatch):
    import backend.app.tools.routine_tool as routine

    monkeypatch.setattr(routine, "load_routines", lambda: {"demo": []})
    with patch.object(RoutineTool, "_run", side_effect=AssertionError("should not run")):
        result = asyncio.run(RoutineTool().execute(action="preview", name="demo"))
    assert result["success"] and result["data"]["steps"] == []


def test_client_cancels_pending_without_confirming():
    client = CompanionClient()
    calls = []

    def request(path, data=None, **kw):
        calls.append((path, data))
        if path == "/api/chat":
            return {
                "session_id": "s1",
                "content": "Needs permission",
                "personality": "zora",
                "pending_confirmation": {"confirmation_token": "secret-token"},
            }
        return {"success": True, "data": {"cancelled": True}}

    client._request = request
    result = client.chat("hello")
    assert calls[0][1] == {"session_id": None, "project_id": "personal", "content": "hello"}
    assert calls[1] == ("/api/actions/cancel", {"confirmation_token": "secret-token", "session_id": "s1"})
    assert "pending_confirmation" not in result and result["companion_approval"] == "cancelled"
    assert client.personality == "zora"


def test_client_handles_uncertain_cancellation_and_no_retry():
    client = CompanionClient()
    calls = []

    def request(path, data=None, **kw):
        calls.append(path)
        if path.endswith("/cancel"):
            raise TimeoutError()
        return {"session_id": "s", "content": "confirm", "pending_confirmation": {"confirmation_token": "token"}}

    client._request = request
    assert client.chat("hi")["companion_approval"] == "unknown"
    assert calls == ["/api/chat", "/api/actions/cancel"]
    with pytest.raises(ValueError):
        CompanionClient(99999)
    with pytest.raises(ValueError):
        client._request = CompanionClient()._request
        client._request("/evil")
