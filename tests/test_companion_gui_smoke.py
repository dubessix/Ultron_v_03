"""GUI smoke test; uses a fake backend. Run with Xvfb or a real display."""

import os
import time

import pytest

pytestmark = pytest.mark.skipif(not os.environ.get("DISPLAY"), reason="A graphical display is required")


def test_tk_window_chat_switch_and_open_dashboard(monkeypatch):
    import tkinter as tk
    from desktop import companion

    class FakeClient:
        personality = "ultron"

        def health(self):
            return "healthy"

        def chat(self, text):
            assert text == "hello"
            return {"content": "Hello from the fake backend.", "companion_approval": "cancelled"}

        def select_personality(self, personality):
            self.personality = personality
            return personality

    opened = []
    monkeypatch.setattr(companion.webbrowser, "open", lambda url: opened.append(url))
    root = tk.Tk()
    try:
        app = companion.CompanionApp(root, FakeClient(), ui_port=5173)

        def until_idle():
            end = time.monotonic() + 5
            while app.busy and time.monotonic() < end:
                root.update()
                time.sleep(0.02)
            assert not app.busy, "UI worker did not finish"

        until_idle()
        assert "healthy" in app.status.get()
        app.entry.insert(0, "hello")
        app.send()
        until_idle()
        assert "Hello from the fake backend." in app.chatbox.get("1.0", "end")
        assert "pending request was cancelled" in app.chatbox.get("1.0", "end")
        app.switch()
        until_idle()
        assert "ZORA" in app.title.get()
        app.open_dashboard()
        assert opened == ["http://127.0.0.1:5173"]
        app.pinned.set(True)
        app.pin()
        root.update()
    finally:
        root.destroy()
