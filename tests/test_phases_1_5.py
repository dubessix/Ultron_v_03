"""Phase 1-5 tests: memory hub, visual memories, personas, skills, local auth.

All tests are offline and use the temporary test runtime; no provider key,
network call or real device is involved.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.memory import memory_settings, visual_memories
from backend.app.personas import store as persona_store
from backend.app.security import local_auth


# ---------------------------------------------------------------- memory settings

def test_memory_settings_roundtrip_and_validation():
    memory_settings.set_memory_settings({"paused": False, "auto_learn": True, "retention_days": 0})
    assert memory_settings.automatic_learning_allowed() is True
    memory_settings.set_memory_settings({"paused": True})
    assert memory_settings.automatic_learning_allowed() is False
    assert memory_settings.get_memory_settings()["paused"] is True
    memory_settings.set_memory_settings({"auto_learn": False, "paused": False})
    assert memory_settings.automatic_learning_allowed() is False
    with pytest.raises(ValueError):
        memory_settings.set_memory_settings({"retention_days": -1})
    with pytest.raises(ValueError):
        memory_settings.set_memory_settings({"unknown": 1})
    memory_settings.set_memory_settings({"paused": False, "auto_learn": True, "retention_days": 0})


def test_retention_prune_deletes_only_old_automatic_memories():
    from backend.app.memory.vector_store import VectorStore

    memory_settings.set_memory_settings({"retention_days": 30})
    store = VectorStore()
    old = (datetime.now(timezone.utc) - timedelta(days=40)).isoformat()
    new = datetime.now(timezone.utc).isoformat()
    store.save_vector_memory("old-auto", "episodic", "old automatic fact", [1.0, 0.0, 0.0, 0.0], {"project_id": "p", "kind": "episodic", "created_at": old})
    store.save_vector_memory("new-auto", "episodic", "new automatic fact", [0.0, 1.0, 0.0, 0.0], {"project_id": "p", "kind": "episodic", "created_at": new})
    store.save_vector_memory("old-explicit", "episodic", "explicit owner fact", [0.0, 0.0, 1.0, 0.0], {"project_id": "p", "kind": "explicit", "created_at": old})
    deleted = memory_settings.prune_expired_memories("p")
    assert deleted == 1
    assert store.get_memory("old-auto") is None
    assert store.get_memory("new-auto") is not None
    assert store.get_memory("old-explicit") is not None
    memory_settings.set_memory_settings({"retention_days": 0})


def test_retention_disabled_keeps_everything():
    from backend.app.memory.vector_store import VectorStore

    memory_settings.set_memory_settings({"retention_days": 0})
    assert memory_settings.prune_expired_memories("p") == 0


# ---------------------------------------------------------------- visual memories

def test_visual_memory_lifecycle_and_hash_binding():
    data = b"\x89PNG\r\n\x1a\n" + b"fake-image-bytes"
    record = visual_memories.add_visual_memory("p", "A quiet desk", "image/png", data)
    assert record["bytes"] == len(data)
    assert record["sha256"] == hashlib.sha256(data).hexdigest()
    listed = visual_memories.list_visual_memories("p")
    assert [item["id"] for item in listed] == [record["id"]]
    loaded = visual_memories.read_image_bytes(record["id"], "p")
    assert loaded is not None and loaded[0] == data
    assert visual_memories.delete_visual_memory(record["id"], "p") is True
    assert visual_memories.list_visual_memories("p") == []


def test_visual_memory_rejects_bad_type_and_oversize():
    with pytest.raises(ValueError):
        visual_memories.add_visual_memory("p", "caption", "text/plain", b"nope")
    with pytest.raises(ValueError):
        visual_memories.add_visual_memory("p", "caption", "image/png", b"x" * (16 * 1024 * 1024))


def test_visual_memory_hash_mismatch_refuses_bytes(tmp_path):
    data = b"image-bytes"
    record = visual_memories.add_visual_memory("p", "caption", "image/png", data)
    # Corrupt the stored file; the bound hash must stop it being served.
    for path in visual_memories._images_dir().glob(f"{record['id']}.*"):
        path.write_bytes(b"tampered")
    assert visual_memories.read_image_bytes(record["id"], "p") is None
    visual_memories.delete_visual_memory(record["id"], "p")


# ---------------------------------------------------------------- personas

def test_persona_crud_and_builtin_protection():
    persona = persona_store.create_persona("Friday", "brisk", "Be short and practical.")
    assert persona["id"].startswith("friday")
    assert persona["builtin"] is False
    assert any(item["id"] == "ultron" for item in persona_store.list_personas())
    instruction = persona_store.persona_instruction(persona["id"])
    assert "Friday" in instruction and "truthful" in instruction
    assert persona_store.persona_instruction("ultron") == ""
    with pytest.raises(ValueError):
        persona_store.delete_persona("ultron")
    with pytest.raises(ValueError):
        persona_store.create_persona("Ultron", "", "x")
    assert persona_store.delete_persona(persona["id"]) is True


# ---------------------------------------------------------------- skills catalog

def test_skills_catalog_matches_registry_ids():
    from backend.app.skills.catalog import build_skill_catalog
    from backend.app.tools.tool_registry import ToolRegistry

    cards = build_skill_catalog()
    ids = {card["id"] for card in cards}
    assert ids == set(ToolRegistry().get_registered_ids())
    assert all(card["risk"]["level"] in (0, 1, 2, 3) for card in cards)


# ---------------------------------------------------------------- provider keys

def test_provider_key_store_roundtrip(tmp_path, monkeypatch):
    from backend.app.brain import provider_key_store

    env = tmp_path / ".env"
    monkeypatch.setattr(provider_key_store, "ENV_PATH", env)
    result = provider_key_store.save_provider_key("groq", "gsk_test_key", 1)
    assert result["success"] is True
    assert env.exists()
    assert oct(env.stat().st_mode)[-3:] == "600"
    text = env.read_text(encoding="utf-8")
    assert "GROQ_API_KEY_1=gsk_test_key" in text
    assert provider_key_store.delete_provider_key("groq", 1)["removed"] is True
    assert "GROQ_API_KEY_1" not in env.read_text(encoding="utf-8")
    with pytest.raises(ValueError):
        provider_key_store.save_provider_key("bogus", "key", 1)


# ---------------------------------------------------------------- local auth

def test_local_auth_verifies_token_and_fails_closed():
    with patch.object(local_auth, "auth_required", return_value=True):
        token = local_auth.ensure_token()
        assert local_auth.verify_token(token) is True
        assert local_auth.verify_token("wrong") is False
        assert local_auth.verify_token(None) is False
    with patch.object(local_auth, "auth_required", return_value=False):
        assert local_auth.verify_token(None) is True


def test_local_auth_middleware_rejects_missing_token():
    from starlette.types import Scope

    app = FastAPI()
    app.add_middleware(local_auth.LocalAuthMiddleware)

    @app.get("/api/secret")
    def secret():
        return {"ok": True}

    @app.get("/api/health")
    def health():
        return {"ok": True}

    client = TestClient(app)
    with patch.object(local_auth, "auth_required", return_value=True):
        local_auth.ensure_token()
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/secret").status_code == 401
        assert client.get("/api/secret", headers={"Authorization": "Bearer wrong"}).status_code == 401
    with patch.object(local_auth, "auth_required", return_value=False):
        assert client.get("/api/secret").status_code == 200


# ---------------------------------------------------------------- API surface

def test_memory_settings_endpoint_roundtrip():
    app = FastAPI()
    from backend.app.router import api_router

    app.include_router(api_router)
    client = TestClient(app)
    response = client.get("/api/settings/memory")
    assert response.status_code == 200
    assert response.json()["settings"]["paused"] is False
    saved = client.post("/api/settings/memory", json={"paused": True})
    assert saved.status_code == 200
    assert saved.json()["settings"]["paused"] is True
    assert client.get("/api/settings/memory").json()["settings"]["paused"] is True
    assert client.post("/api/settings/memory", json={"paused": "yes"}).status_code == 422
    client.post("/api/settings/memory", json={"paused": False})


def test_personas_and_skills_endpoints():
    app = FastAPI()
    from backend.app.router import api_router

    app.include_router(api_router)
    client = TestClient(app)
    listed = client.get("/api/personas")
    assert listed.status_code == 200
    assert {item["id"] for item in listed.json()["personas"]} >= {"ultron", "zora"}
    created = client.post("/api/personas", json={"name": "Tester", "personality_prompt": "Be brief."})
    assert created.status_code == 200
    persona_id = created.json()["persona"]["id"]
    assert client.delete(f"/api/personas/{persona_id}").status_code == 200
    assert client.delete("/api/personas/ultron").status_code == 400
    catalog = client.get("/api/skills/catalog")
    assert catalog.status_code == 200
    assert catalog.json()["summary"]["total"] > 0


def test_unknown_persona_rejected_by_chat_personality_route():
    app = FastAPI()
    from backend.app.router import api_router

    app.include_router(api_router)
    client = TestClient(app)
    response = client.post("/api/personality", json={"session_id": "s1", "personality": "does-not-exist"})
    assert response.status_code == 400
