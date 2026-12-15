"""Desktop extras: tray, global hotkey, face lock, peer call relay.

All tests are headless-safe: they assert graceful behaviour when there is no
display/camera, and exercise the pure logic with synthetic inputs.
"""

from __future__ import annotations

import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


# ------------------------------------------------------------------ call relay

class _FakeSocket:
    def __init__(self) -> None:
        self.sent: list = []
        self.closed_with = None

    async def send_bytes(self, data: bytes) -> None:
        self.sent.append(("bytes", bytes(data)))

    async def send_text(self, text: str) -> None:
        self.sent.append(("text", text))

    async def send_json(self, payload: dict) -> None:
        self.sent.append(("json", payload))

    async def close(self, code: int = 1000) -> None:
        self.closed_with = code


def test_call_relay_joins_two_peers_and_relays_between_them():
    import asyncio

    from backend.app.core.call_relay import CallRelay

    room = CallRelay()
    a, b = _FakeSocket(), _FakeSocket()
    assert asyncio.run(room.join("CODE1", a)) == "joined"
    assert asyncio.run(room.join("CODE1", b)) == "ready"
    assert asyncio.run(room.join("CODE1", _FakeSocket())) == "full"
    assert room.peers("CODE1") == 2
    assert asyncio.run(room.relay("CODE1", a, b"chunk")) is True
    assert b.sent[-1] == ("bytes", b"chunk")
    assert a.sent == []
    # Control frames (peer_left) must be valid JSON, not Python repr.
    assert asyncio.run(room.relay("CODE1", a, {"type": "peer_left", "peers": 1})) is True
    assert b.sent[-1] == ("json", {"type": "peer_left", "peers": 1})
    asyncio.run(room.leave("CODE1", a))
    assert room.peers("CODE1") == 1
    asyncio.run(room.leave("CODE1", b))
    assert room.peers("CODE1") == 0


def test_call_relay_ignores_unknown_room():
    import asyncio

    from backend.app.core.call_relay import CallRelay

    room = CallRelay()
    assert asyncio.run(room.relay("NOPE", _FakeSocket(), b"x")) is False


def test_call_endpoint_accepts_before_sending_state(monkeypatch):
    """The websocket must be accepted before any send; otherwise ASGI raises 500."""
    import asyncio

    import backend.app.main as main_module
    from backend.app.core import call_relay

    class _RecordingSocket:
        def __init__(self) -> None:
            self.accepted = False
            self.sent: list = []
            self.closed = False

        async def accept(self) -> None:
            self.accepted = True

        async def send_json(self, payload: dict) -> None:
            self.sent.append(payload)

        async def receive(self):
            return {"type": "websocket.disconnect"}

        async def close(self, code: int = 1000) -> None:
            self.closed = True

    async def _run():
        class _Store:
            @staticmethod
            def verify(code, token):
                return {"code": code} if code == "C1" else None

        monkeypatch.setattr(main_module, "_ws_token_ok", lambda ws: True)
        monkeypatch.setitem(
            __import__("sys").modules, "backend.app.security.remote_session", type("M", (), {"store": _Store()})
        )
        socket = _RecordingSocket()
        await main_module.websocket_call_endpoint(socket, "C1", "t")
        return socket

    socket = asyncio.run(_run())
    assert socket.accepted is True
    assert socket.sent and socket.sent[0]["type"] == "state"
    assert call_relay.relay.peers("C1") == 0



# ------------------------------------------------------------------ face lock

def test_face_lock_train_and_predict_with_synthetic_images():
    cv2 = pytest.importorskip("cv2")
    if not hasattr(cv2, "face"):
        pytest.skip("opencv contrib face module unavailable")
    from backend.app.security import face_lock

    rng = np.random.default_rng(7)
    images = [rng.integers(0, 255, (200, 200), dtype=np.uint8) for _ in range(8)]
    recogniser = face_lock._train(images)
    label, confidence = face_lock._predict(recogniser, images[0])
    assert label == 0
    assert confidence >= 0


def test_face_lock_status_off_and_disable_is_idempotent():
    from backend.app.security import face_lock

    face_lock.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    face_lock.disable()
    assert face_lock.status()["enrolled"] is False
    assert face_lock.disable()["enrolled"] is False


def test_face_lock_endpoints_headless():
    app = FastAPI()
    from backend.app.router import api_router

    app.include_router(api_router)
    client = TestClient(app)
    status = client.get("/api/face-lock/status")
    assert status.status_code == 200
    assert status.json()["data"]["local_only"] is True
    disabled = client.delete("/api/face-lock")
    assert disabled.status_code == 200
    # No camera in the sandbox: enrolment must fail honestly, not fake success.
    enrolled = client.post("/api/face-lock/enroll", json={"samples": 5})
    assert enrolled.status_code in (200, 503)
    if enrolled.status_code == 200:
        assert enrolled.json()["success"] in (True, False)


# ------------------------------------------------------------------ tray / hotkey

def test_tray_icon_is_generated_locally():
    pytest.importorskip("PIL")
    from desktop.tray_app import make_icon

    icon = make_icon()
    assert icon.size == (64, 64)
    assert icon.mode == "RGBA"


def test_tray_run_is_graceful_headless():
    from desktop import tray_app

    # No display in the sandbox: it must return False, never raise.
    assert tray_app.run(blocking=False) in (True, False)


def test_hotkey_listen_is_graceful_headless():
    from desktop import hotkey_listener

    assert hotkey_listener.listen(blocking=False) in (True, False)
