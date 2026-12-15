"""Store a provider key in the owner's local .env file (owner-only permissions).

The key is never returned by the API.  The existing API key manager reloads the
environment on process start; a backend restart is required for a newly saved
key to take effect, which the UI states plainly.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, Optional

from backend.app.install_paths import ENV_PATH

_PROVIDERS = ("groq", "gemini", "nvidia")
_PREFIX = {"groq": "GROQ_API_KEY", "gemini": "GEMINI_API_KEY", "nvidia": "NVIDIA_API_KEY"}
_MAX_KEY_LENGTH = 400


def provider_configured(provider: str) -> bool:
    from backend.app.brain.api_key_manager import APIKeyManager

    try:
        return bool(APIKeyManager().has_real_key(provider))
    except Exception:
        return False


def save_provider_key(provider: str, key: str, slot: int = 1) -> Dict[str, object]:
    provider = str(provider or "").strip().lower()
    if provider not in _PROVIDERS:
        raise ValueError("Choose groq, gemini or nvidia.")
    clean = str(key or "").strip()
    if not clean or len(clean) > _MAX_KEY_LENGTH:
        raise ValueError("Key must be 1-400 characters.")
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", clean):
        raise ValueError("Key contains unsupported characters.")
    try:
        slot = int(slot)
    except (TypeError, ValueError):
        raise ValueError("slot must be a whole number.")
    if slot < 1 or slot > 4:
        raise ValueError("slot must be between 1 and 4.")
    variable = f"{_PREFIX[provider]}_{slot}"
    path = Path(ENV_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = ""
    if path.exists():
        existing = path.read_text(encoding="utf-8")
    lines = [line for line in existing.splitlines() if line.strip()]
    pattern = re.compile(rf"^\s*(?:export\s+)?{re.escape(variable)}\s*=.*$")
    lines = [line for line in lines if not pattern.match(line)]
    if not any(line.strip() for line in lines):
        lines = []
    lines.append(f"{variable}={clean}")
    tmp = path.with_suffix(".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)
    os.chmod(path, 0o600)
    return {
        "success": True,
        "provider": provider,
        "slot": slot,
        "variable": variable,
        "restart_required": True,
        "stored_locally": True,
    }


def delete_provider_key(provider: str, slot: int = 1) -> Dict[str, object]:
    provider = str(provider or "").strip().lower()
    if provider not in _PROVIDERS:
        raise ValueError("Choose groq, gemini or nvidia.")
    variable = f"{_PREFIX[provider]}_{slot}"
    path = Path(ENV_PATH)
    if not path.exists():
        return {"success": True, "removed": False, "variable": variable}
    lines = path.read_text(encoding="utf-8").splitlines()
    pattern = re.compile(rf"^\s*(?:export\s+)?{re.escape(variable)}\s*=.*$")
    kept = [line for line in lines if not pattern.match(line)]
    removed = len(kept) != len(lines)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)
    os.chmod(path, 0o600)
    return {"success": True, "removed": removed, "variable": variable, "restart_required": True}
