"""Phase 8 (partial): bounded remote pairing for a second device.

This is NOT a mobile app, a call, or end-to-end encryption. It issues a short
lived pairing code plus a secret token so another browser/device on this
account can open a read/write chat relay to this machine. It is intended to be
enabled only together with ``security.require_auth`` and a trusted network.
"""

from __future__ import annotations

import secrets
import threading
import time
from typing import Any, Dict, Optional

CODE_TTL_SECONDS = 600.0
MAX_SESSIONS = 3
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class RemoteSessionStore:
    def __init__(self, ttl_seconds: float = CODE_TTL_SECONDS) -> None:
        self._ttl = ttl_seconds
        self._lock = threading.RLock()
        self._items: Dict[str, Dict[str, Any]] = {}

    def create(self, project_id: str = "personal") -> Dict[str, str]:
        with self._lock:
            self._prune()
            if len(self._items) >= MAX_SESSIONS:
                raise RuntimeError("Too many remote pairing codes; try again shortly.")
            code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))
            while code in self._items:
                code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))
            token = secrets.token_urlsafe(24)
            self._items[code] = {"token": token, "project_id": project_id, "created": time.time(),
                                 "paired": False, "session_id": None}
            return {"code": code, "token": token, "ttl_seconds": int(self._ttl)}

    def verify(self, code: str, token: Optional[str]) -> Optional[Dict[str, Any]]:
        with self._lock:
            self._prune()
            item = self._items.get(str(code or "").upper())
            if not item or not token:
                return None
            if not secrets.compare_digest(str(token), item["token"]):
                return None
            item["paired"] = True
            return {"code": code, "project_id": item["project_id"]}

    def get(self, code: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            self._prune()
            return self._items.get(str(code or "").upper())

    def _prune(self) -> None:
        now = time.time()
        for code in [c for c, item in self._items.items() if now - item["created"] >= self._ttl]:
            self._items.pop(code, None)


store = RemoteSessionStore()
