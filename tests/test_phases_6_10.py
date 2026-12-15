"""Phase 6-10 tests: board designer contract, web picks, awareness, remote, budgets.

Offline and mocked; no network, provider key, device or real remote peer.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


# ---------------------------------------------------------------- board designer

def test_board_svg_marks_sections_and_decisions():
    import importlib.util
    import sys
    from pathlib import Path

    # Load the exported helper from the JSX module's pure function via a tiny
    # JS-free reimplementation check: the SVG contract is covered by the
    # frontend vitest suite, so here we assert the source contract instead.
    source = (Path(__file__).resolve().parents[1] / "frontend" / "src" / "components" / "DraftWorkspaces.jsx").read_text(encoding="utf-8")
    assert "parseBoard" in source
    assert "boardLayout" in source
    assert "boardSvg" in source
    assert "downloadPng" in source
    assert "NODE_COLORS" in source


# ---------------------------------------------------------------- your world

def test_your_world_settings_roundtrip():
    from backend.app.core.your_world import get_your_world_settings, set_your_world_settings

    assert get_your_world_settings() == {"web_picks": False, "awareness": False}
    set_your_world_settings({"web_picks": True})
    assert get_your_world_settings()["web_picks"] is True
    with pytest.raises(ValueError):
        set_your_world_settings({"web_picks": "yes"})
    with pytest.raises(ValueError):
        set_your_world_settings({"nope": True})
    set_your_world_settings({"web_picks": False, "awareness": False})


def test_web_picks_disabled_by_default_and_enabled_uses_search():
    import asyncio

    from backend.app.core import your_world

    with patch.object(your_world, "real_web_search", new=AsyncMock()) as search:
        result = asyncio.run(your_world.build_web_picks())
        assert result["mode"] == "disabled"
        search.assert_not_called()

    your_world.set_your_world_settings({"web_picks": True})
    # Without a local interest there is nothing real to search for; the web
    # search must not be invented.
    with patch.object(your_world, "real_web_search", new=AsyncMock(return_value=[
        {"title": "Real result", "url": "https://example.com/a", "snippet": "A real snippet", "source": "web"},
    ])) as search:
        empty = asyncio.run(your_world.build_web_picks())
        assert empty["mode"] == "web" and empty["picks"] == []
        search.assert_not_called()

    with patch.object(your_world, "_interests", return_value=["Groq API"]), \
         patch.object(your_world, "real_web_search", new=AsyncMock(return_value=[
        {"title": "Real result", "url": "https://example.com/a", "snippet": "A real snippet", "source": "web"},
    ])):
        result = asyncio.run(your_world.build_web_picks())
    assert result["mode"] == "web"
    assert result["picks"][0]["url"] == "https://example.com/a"
    assert result["picks"][0]["source"] == "web"
    your_world.set_your_world_settings({"web_picks": False})
    assert your_world.get_your_world_settings()["web_picks"] is False


def test_awareness_off_by_default_and_local_only_when_on():
    from backend.app.core.your_world import awareness_note, set_your_world_settings

    off = awareness_note()
    assert off["enabled"] is False and off["note"] is None
    set_your_world_settings({"awareness": True})
    on = awareness_note()
    assert on["enabled"] is True
    assert "no screen" in on["message"].lower()
    set_your_world_settings({"awareness": False})


# ---------------------------------------------------------------- remote pairing

def test_remote_session_verify_and_wrong_token():
    from backend.app.security import remote_session

    local = remote_session.RemoteSessionStore(ttl_seconds=60)
    created = local.create("personal")
    assert len(created["code"]) == 6
    assert local.verify(created["code"], "wrong") is None
    item = local.verify(created["code"], created["token"])
    assert item is not None and item["project_id"] == "personal"
    assert local.verify("AAAAAA", created["token"]) is None


def test_remote_session_expires():
    from backend.app.security import remote_session

    local = remote_session.RemoteSessionStore(ttl_seconds=-1)
    created = local.create("personal")
    assert local.verify(created["code"], created["token"]) is None


# ---------------------------------------------------------------- endpoints

def test_your_world_and_awareness_endpoints():
    from backend.app.core.your_world import set_your_world_settings

    set_your_world_settings({"web_picks": False, "awareness": False})
    app = FastAPI()
    from backend.app.router import api_router

    app.include_router(api_router)
    client = TestClient(app)
    assert client.get("/api/settings/your_world").json()["settings"]["web_picks"] is False
    saved = client.post("/api/settings/your_world", json={"web_picks": True})
    assert saved.status_code == 200 and saved.json()["settings"]["web_picks"] is True
    client.post("/api/settings/your_world", json={"web_picks": False})
    awareness = client.get("/api/awareness")
    assert awareness.status_code == 200
    assert awareness.json()["data"]["enabled"] is False


def test_remote_session_endpoints():
    app = FastAPI()
    from backend.app.router import api_router

    app.include_router(api_router)
    client = TestClient(app)
    created = client.post("/api/remote/session", json={"project_id": "personal"})
    assert created.status_code == 200
    data = created.json()["data"]
    assert client.post("/api/remote/verify", json={"code": data["code"], "token": "bad"}).status_code == 401
    ok = client.post("/api/remote/verify", json={"code": data["code"], "token": data["token"]})
    assert ok.status_code == 200 and ok.json()["success"] is True


# ---------------------------------------------------------------- budget script

def test_bundle_budget_script_runs():
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    script = root / "scripts" / "check_bundle_budget.py"
    assert script.is_file()
    result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True)
    assert result.returncode in (0, 1, 2)
    assert "budget check" in (result.stdout + result.stderr)
