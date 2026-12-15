"""OS detection and doctor are read-only; graphical tests run separately under Xvfb."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "content,matched",
    [
        ("ID=arch\n", True),
        ('ID=manjaro\nID_LIKE="arch"\n', True),
        ('ID=derivative\nID_LIKE="debian arch"\n', True),
        ("ID=ubuntu\nID_LIKE=debian\n", False),
        ("ID=archival\n", False),
        ('ID=debian\nNAME="arch"\n', False),
    ],
)
def test_arch_detection_without_executing_file(tmp_path, content, matched):
    osfile = tmp_path / "release"
    osfile.write_text(content + "\nINJECT=$(touch /tmp/ultron-test-should-never-run)\n")
    result = subprocess.run(["bash", str(ROOT / "scripts/is_arch_linux.sh"), str(osfile)], check=False)
    assert (result.returncode == 0) is matched


def test_doctor_json_works_without_display():
    env = dict(os.environ, XDG_CURRENT_DESKTOP="XFCE")
    env.pop("DISPLAY", None)
    env.pop("WAYLAND_DISPLAY", None)
    env.pop("XDG_SESSION_TYPE", None)
    proc = subprocess.run(
        [sys.executable, "-m", "desktop.doctor"], cwd=ROOT, env=env, capture_output=True, text=True, check=True
    )
    data = json.loads(proc.stdout)
    assert data["desktop"] == "xfce"
    assert data["session_type"] == "unknown"
    assert not data["display_variable_present"]
    assert "git" in data["commands_present"]
    assert "not tested" in data["notes"][1]
