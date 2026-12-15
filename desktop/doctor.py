"""Read-only Arch/XFCE feasibility checks. Never installs packages or contacts services."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
from pathlib import Path

from backend.app.linux_desktop import capabilities


def report() -> dict:
    gui = capabilities()
    desktop_commands = dict(gui["commands"])
    for name in ("git", "python3", "node", "npm", "google-chrome", "microsoft-edge", "chromium"):
        desktop_commands[name] = bool(shutil.which(name))
    try:
        tkinter_available = importlib.util.find_spec("tkinter") is not None
        if tkinter_available:
            import _tkinter  # noqa: F401
    except (ImportError, ValueError):
        tkinter_available = False
    prebuilt = Path(__file__).resolve().parents[1] / "frontend" / "prebuilt"
    return {
        "platform": sys.platform,
        "desktop": gui["desktop"],
        "session_type": gui["session_type"],
        "display_variable_present": gui["display_available"],
        "session_bus_variable_present": gui["session_bus_available"],
        "python_version": sys.version.split()[0],
        "tkinter_importable": tkinter_available,
        "prebuilt_files_present": (prebuilt / "index.html").is_file() and (prebuilt / "build-meta.json").is_file(),
        "commands_present": desktop_commands,
        "notes": [
            "Environment variables and executable presence do not verify access, functionality or security.",
            "Voice recognition, audio playback, API keys and provider connectivity are not tested.",
            "Mini companion currently uses an unauthenticated local API and is experimental.",
            "Wayland and X11 desktop permissions/features differ; actual XFCE testing is required.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
