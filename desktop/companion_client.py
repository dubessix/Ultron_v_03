"""Experimental loopback-only companion transport. No shell, retries or redirects."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

MAX_RESPONSE = 2 * 1024 * 1024


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class CompanionClient:
    def __init__(self, port: int = 8000, token: str = ""):
        if not 1 <= int(port) <= 65535:
            raise ValueError("Invalid local backend port")
        self.base = f"http://127.0.0.1:{int(port)}"
        # Phase 5: optional local pairing token (kept in memory only).
        self.token = str(token or "").strip()
        # Ignore proxy environment variables, and never forward text/tokens via redirects.
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
        self.session_id = None
        self.personality = "ultron"

    def _request(self, path: str, data=None, timeout: float = 180):
        allowed = {"/api/health", "/api/chat", "/api/personality", "/api/actions/cancel"}
        if path not in allowed:
            raise ValueError("Unsupported endpoint")
        payload = None if data is None else json.dumps(data).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(self.base + path, data=payload, headers=headers)
        with self.opener.open(req, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ValueError("Backend response too large")
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("Invalid backend response")
        return parsed

    def health(self):
        data = self._request("/api/health", timeout=5)
        if data.get("status") not in {"healthy", "degraded"} or not isinstance(data.get("system_metrics"), dict):
            raise ValueError("Unexpected backend health response")
        return data["status"]

    def select_personality(self, personality: str):
        if personality not in {"ultron", "zora"}:
            raise ValueError("Unsupported personality")
        data = self._request("/api/personality", {"session_id": self.session_id, "personality": personality})
        if not data.get("success") or data.get("personality") != personality or not data.get("session_id"):
            raise ValueError("Personality change was not confirmed")
        self.session_id, self.personality = data["session_id"], personality
        return personality

    def chat(self, text: str):
        text = str(text or "").strip()
        if not text or len(text) > 12000:
            raise ValueError("Enter a message up to 12000 characters")
        # Never automatically retry: a timed-out request may have executed tools.
        data = self._request("/api/chat", {"session_id": self.session_id, "project_id": "personal", "content": text})
        if not isinstance(data.get("content"), str) or not data.get("session_id"):
            raise ValueError("Invalid chat response; check the dashboard before retrying")
        self.session_id = data["session_id"]
        self.personality = (
            data.get("personality") if data.get("personality") in {"ultron", "zora"} else self.personality
        )
        pending = data.get("pending_confirmation")
        if isinstance(pending, dict) and pending.get("confirmation_token"):
            try:
                result = self._request(
                    "/api/actions/cancel",
                    {
                        "confirmation_token": pending["confirmation_token"],
                        "session_id": self.session_id,
                    },
                    timeout=10,
                )
                cancelled = result.get("success") is True and (result.get("data") or {}).get("cancelled") is True
            except Exception:
                cancelled = False
            # Do not expose/keep confirmation tokens. Earlier tool steps may already have executed.
            data["companion_approval"] = "cancelled" if cancelled else "unknown"
        data.pop("pending_confirmation", None)
        return data
