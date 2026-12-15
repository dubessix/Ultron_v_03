"""Global push-to-talk hotkey listener (pynput).

Opt-in and local. The default combo is Ctrl+Alt+Space (the XFCE binding uses
Ctrl+Super+Space). Pressing it opens the dashboard ready to listen; a real
microphone still needs the user's permission in the browser.

If pynput or an X server is unavailable, the listener reports that honestly
and exits instead of pretending to work.
"""

from __future__ import annotations

import os
import sys
import threading
import webbrowser

DEFAULT_COMBO = "<ctrl>+<alt>+space"
DASHBOARD_URL = "http://127.0.0.1:5173"


def _open_dashboard(url: str) -> None:
    try:
        webbrowser.open(url)
    except Exception:
        pass


def listen(combo: str = DEFAULT_COMBO, url: str = DASHBOARD_URL, blocking: bool = True) -> bool:
    """Start a global hotkey that opens the dashboard. Never raises."""
    try:
        from pynput import keyboard
    except Exception as exc:  # noqa: BLE001 - headless / missing deps
        print(f"[hotkey] unavailable: {exc}")
        return False

    def on_activate():
        _open_dashboard(url)

    try:
        hotkeys = keyboard.GlobalHotKeys({combo: on_activate})
    except Exception as exc:  # noqa: BLE001 - no display / permissions
        print(f"[hotkey] could not bind {combo}: {exc}")
        return False

    if blocking:
        try:
            with hotkeys:
                print(f"[hotkey] listening for {combo} (Ctrl+C to stop)")
                hotkeys.join()
        except KeyboardInterrupt:
            pass
        except Exception as exc:  # noqa: BLE001
            print(f"[hotkey] stopped: {exc}")
        return False

    threading.Thread(target=lambda: hotkeys.run(), daemon=True).start()
    return True


def main() -> int:
    combo = os.environ.get("ULTRON_HOTKEY", DEFAULT_COMBO)
    url = sys.argv[1] if len(sys.argv) > 1 else DASHBOARD_URL
    listen(combo, url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
