"""Owner-created personas stored locally as bounded JSON.

Ultron and Zora remain the built-in defaults and cannot be overwritten or
deleted.  A custom persona only adds a name, a voice hint and a fixed behaviour
instruction; it is not a new model, and it does not grant new tool access.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.app.runtime_paths import runtime_data_path

_STORE_NAME = "personas.json"
_MAX_PERSONAS = 20
_SAFE_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
_BUILTIN = {
    "ultron": {
        "id": "ultron",
        "name": "Ultron",
        "voice": "calm, precise, dry",
        "personality_prompt": "Focused engineering partner: crisp, observant, practical, with restrained dry wit.",
        "theme": "emerald",
        "builtin": True,
    },
    "zora": {
        "id": "zora",
        "name": "Zora",
        "voice": "warm, patient",
        "personality_prompt": "Calm study/planning companion: warm, patient, encouraging without inventing feelings.",
        "theme": "pink",
        "builtin": True,
    },
}


def _store_path() -> Path:
    return runtime_data_path(_STORE_NAME)


def _load() -> List[Dict[str, Any]]:
    try:
        data = json.loads(_store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []


def _save(items: List[Dict[str, Any]]) -> None:
    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(items, indent=1), encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)


def list_personas() -> List[Dict[str, Any]]:
    """Built-ins first, then custom personas newest first."""
    custom = sorted(_load(), key=lambda item: str(item.get("created_at") or ""), reverse=True)
    return [_public(item) for item in (list(_BUILTIN.values()) + custom)]


def get_persona(persona_id: str) -> Optional[Dict[str, Any]]:
    persona_id = str(persona_id or "").strip().lower()
    if persona_id in _BUILTIN:
        return dict(_BUILTIN[persona_id])
    for item in _load():
        if str(item.get("id")) == persona_id:
            return _public(item)
    return None


def is_known_persona(persona_id: str) -> bool:
    return get_persona(persona_id) is not None


def create_persona(name: str, voice: str, personality_prompt: str, theme: str = "slate") -> Dict[str, Any]:
    clean_name = str(name or "").strip()
    if not clean_name or len(clean_name) > 60:
        raise ValueError("Name must be 1-60 characters.")
    if clean_name.lower() in _BUILTIN:
        raise ValueError("That name is reserved for a built-in assistant.")
    clean_voice = str(voice or "").strip()[:80]
    clean_prompt = str(personality_prompt or "").strip()
    if not clean_prompt or len(clean_prompt) > 1200:
        raise ValueError("Personality instruction must be 1-1200 characters.")
    clean_theme = str(theme or "slate").strip().lower()[:40]
    if not re.fullmatch(r"[a-z0-9-]{0,40}", clean_theme):
        clean_theme = "slate"
    items = _load()
    if len(items) >= _MAX_PERSONAS:
        raise ValueError(f"At most {_MAX_PERSONAS} custom personas are kept; delete one first.")
    base = re.sub(r"[^a-z0-9]+", "-", clean_name.lower()).strip("-") or "persona"
    persona_id = base
    suffix = 1
    while any(str(item.get("id")) == persona_id for item in items):
        suffix += 1
        persona_id = f"{base}-{suffix}"[:48]
    record = {
        "id": persona_id,
        "name": clean_name,
        "voice": clean_voice,
        "personality_prompt": clean_prompt,
        "theme": clean_theme,
        "builtin": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    items.append(record)
    _save(items)
    return _public(record)


def update_persona(persona_id: str, patch: Dict[str, Any]) -> Dict[str, Any]:
    persona_id = str(persona_id or "").strip().lower()
    if persona_id in _BUILTIN:
        raise ValueError("Built-in assistants cannot be changed.")
    items = _load()
    for index, item in enumerate(items):
        if str(item.get("id")) == persona_id:
            merged = dict(item)
            for key in ("name", "voice", "personality_prompt", "theme"):
                if key in patch:
                    merged[key] = patch[key]
            cleaned = create_persona(
                merged.get("name", ""),
                merged.get("voice", ""),
                merged.get("personality_prompt", ""),
                merged.get("theme", "slate"),
            )
            # create_persona allocates a fresh id; keep the original identity.
            cleaned.pop("id", None)
            merged.update({key: value for key, value in cleaned.items() if key != "id"})
            merged["id"] = persona_id
            merged["created_at"] = item.get("created_at") or datetime.now(timezone.utc).isoformat()
            items[index] = merged
            _save(items)
            return _public(merged)
    raise ValueError("Persona not found.")


def delete_persona(persona_id: str) -> bool:
    persona_id = str(persona_id or "").strip().lower()
    if persona_id in _BUILTIN:
        raise ValueError("Built-in assistants cannot be deleted.")
    items = _load()
    remaining = [item for item in items if str(item.get("id")) != persona_id]
    if len(remaining) == len(items):
        return False
    _save(remaining)
    return True


def persona_instruction(persona_id: str) -> str:
    """A fixed instruction block for the system prompt (never raw history)."""
    persona = get_persona(persona_id)
    if not persona or persona.get("builtin"):
        return ""
    return (
        "\n\n[CUSTOM_PERSONA]\n"
        f"Name: {persona['name']}. Voice: {persona['voice'] or 'natural'}.\n"
        f"Behaviour: {persona['personality_prompt']}\n"
        "Stay truthful and follow the same safety rules as Ultron and Zora. "
        "This is an owner-created persona, not a claim of real feelings or memory.\n"
        "[/CUSTOM_PERSONA]"
    )


def _public(item: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": str(item.get("id")),
        "name": str(item.get("name") or "")[:60],
        "voice": str(item.get("voice") or "")[:80],
        "personality_prompt": str(item.get("personality_prompt") or "")[:1200],
        "theme": str(item.get("theme") or "slate")[:40],
        "builtin": bool(item.get("builtin")),
        "created_at": str(item.get("created_at") or ""),
    }
