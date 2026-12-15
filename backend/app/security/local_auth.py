"""Optional bearer-token protection for the loopback API and WebSockets.

This is *not* a full security audit.  It stops another local program or a web
page from silently using the API, but it cannot stop malicious code already
running as the same OS user.  Enable it with ``security.require_auth: true`` in
config.yaml; when enabled the API fails closed (missing/invalid token -> 401).

Pairing model: the launcher creates a random token with owner-only file
permissions and shows it once.  The owner pastes it into the dashboard, which
keeps it in this browser's local storage and sends it as a bearer token.
"""

from __future__ import annotations

import hmac
import os
import secrets
from pathlib import Path
from typing import Optional, Tuple

from backend.app.install_paths import CONFIG_PATH
from backend.app.runtime_paths import runtime_data_path

_TOKEN_FILE = "local_token"
_EXEMPT_PATHS = {
    "/api/health",
    "/api/healthz",
    "/api/auth/status",
    "/api/auth/pair",
}


def _config() -> dict:
    import yaml

    try:
        data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def auth_required() -> bool:
    security = _config().get("security") or {}
    return bool(security.get("require_auth", False))


def _token_path() -> Path:
    return runtime_data_path(_TOKEN_FILE)


def ensure_token() -> str:
    """Return the current token, creating a fresh owner-only one if absent."""
    path = _token_path()
    try:
        existing = path.read_text(encoding="utf-8").strip()
        if existing:
            return existing
    except OSError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(token, encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)
    os.chmod(path, 0o600)
    return token


def verify_token(token: Optional[str]) -> bool:
    if not auth_required():
        return True
    if not token:
        return False
    try:
        expected = _token_path().read_text(encoding="utf-8").strip()
    except OSError:
        return False
    return hmac.compare_digest(token, expected)


def extract_bearer(request_headers) -> Optional[str]:
    raw = request_headers.get("authorization") or request_headers.get("Authorization") or ""
    if not raw.lower().startswith("bearer "):
        return None
    return raw[7:].strip()


class LocalAuthMiddleware:
    """FastAPI/Starlette middleware enforcing the optional bearer token."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path") or ""
        if not auth_required() or path in _EXEMPT_PATHS:
            await self.app(scope, receive, send)
            return
        headers = {key.decode("latin-1").lower(): value.decode("latin-1") for key, value in scope.get("headers") or []}
        if not verify_token(extract_bearer(headers)):
            await self._reject(send, 401, "Missing or invalid local token.")
            return
        origin = headers.get("origin")
        if origin and not _origin_allowed(origin):
            await self._reject(send, 403, "Origin is not allowed.")
            return
        await self.app(scope, receive, send)

    @staticmethod
    async def _reject(send, status: int, message: str) -> None:
        body = ('{"detail":"' + message + '"}').encode("utf-8")
        await send(
            {
                "type": "http.response.start",
                "status": status,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
            }
        )
        await send({"type": "http.response.body", "body": body})


def _origin_allowed(origin: str) -> bool:
    import yaml

    try:
        config = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
        port = int((config.get("server", {}) or {}).get("frontend_port", 5173))
    except (OSError, ValueError, TypeError):
        port = 5173
    allowed = {
        f"http://localhost:{port}",
        f"http://127.0.0.1:{port}",
        f"https://localhost:{port}",
        f"https://127.0.0.1:{port}",
    }
    return origin.rstrip("/") in allowed


def websocket_token_ok(query_string: str) -> bool:
    """Verify a ``token`` query parameter for a WebSocket handshake."""
    if not auth_required():
        return True
    from urllib.parse import parse_qs

    values = parse_qs(query_string or "").get("token") or []
    return verify_token(values[0] if values else None)
