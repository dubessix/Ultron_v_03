"""Optional system tray icon for the desktop (pystray + Pillow).

Best-effort by design: if pystray/Pillow are missing, or there is no display
(Wayland/X11 session), it prints a short reason and exits 0. The full dashboard
never depends on the tray. All actions are local; nothing leaves the machine.
"""

from __future__ import annotations

import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from typing import Optional

DASHBOARD_URL = "http://127.0.0.1:5173"


def make_icon():
    """A small teal orb, generated locally (no bundled binary needed)."""
    from PIL import Image, ImageDraw

    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((6, 6, size - 6, size - 6), fill=(13, 148, 136, 255), outline=(110, 231, 183, 255), width=3)
    draw.ellipse((size // 2 - 7, size // 2 - 7, size // 2 + 7, size // 2 + 7), fill=(9, 20, 27, 255))
    return image


def _open_dashboard(url: str) -> None:
    try:
        webbrowser.open(url)
    except Exception:
        pass


def _bind_push_to_talk() -> str:
    """Ask the CLI to bind the XFCE push-to-talk shortcut. Returns a message."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "backend.app.cli", "pushtotalk", "bind"],
            capture_output=True, text=True, timeout=60,
        )
        return (result.stdout or result.stderr or "").strip() or "Push-to-talk bind requested."
    except Exception as exc:  # noqa: BLE001 - tray must never crash the app
        return f"Could not bind push-to-talk: {exc}"


def _stop_request_path() -> Optional[Path]:
    """Mirror the launcher's stop-request file so 'Stop Ultron' works from the tray."""
    try:
        from backend.app.install_paths import APPLICATION_HOME

        lock_id = __import__("hashlib").sha256(str(APPLICATION_HOME).encode("utf-8")).hexdigest()[:16]
        return Path("/tmp") / f"ultron-stop-{lock_id}.request"
    except Exception:
        return None


def build_tray(url: str = DASHBOARD_URL):
    """Create the pystray Icon with a small local menu."""
    import pystray
    from pystray import MenuItem, Menu

    def on_open(icon, _item):
        _open_dashboard(url)

    def on_bind(icon, _item):
        message = _bind_push_to_talk()
        try:
            icon.notify(message, "Ultron")
        except Exception:
            pass

    def on_stop(icon, _item):
        path = _stop_request_path()
        if path is not None:
            try:
                path.write_text("stop", encoding="utf-8")
            except OSError:
                pass
        icon.stop()

    menu = Menu(
        MenuItem("Open dashboard", on_open, default=True),
        MenuItem("Bind push-to-talk", on_bind),
        MenuItem("Stop Ultron", on_stop),
    )
    return pystray.Icon("ultron", make_icon(), "Ultron", menu)


def run(url: str = DASHBOARD_URL, blocking: bool = True) -> bool:
    """Start the tray icon. Returns False (never raises) when unavailable."""
    try:
        icon = build_tray(url)
    except Exception as exc:  # noqa: BLE001 - headless / missing deps
        print(f"[tray] not available: {exc}")
        return False
    if blocking:
        try:
            icon.run()
        except Exception as exc:  # noqa: BLE001
            print(f"[tray] stopped: {exc}")
        return False
    threading.Thread(target=lambda: icon.run(), daemon=True).start()
    return True


def main() -> int:
    url = sys.argv[1] if len(sys.argv) > 1 else DASHBOARD_URL
    return 0 if run(url) else 0


if __name__ == "__main__":
    raise SystemExit(main())
