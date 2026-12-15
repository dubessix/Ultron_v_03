"""The shipped prebuilt manifest must be usable by the launcher without Node.

launcher._prepare_from_prebuilt expects ``files`` as ``{relative: sha256}``.
A list of names (an earlier ship script bug) makes it raise and fall back to
an npm build, which breaks installs on machines without Node.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from launcher import ServiceLauncher

ROOT = Path(__file__).resolve().parents[1]
PREBUILT = ROOT / "frontend" / "prebuilt"
METADATA = PREBUILT / "build-meta.json"
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def test_manifest_files_are_checksum_map_not_a_list():
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    files = metadata.get("files")
    assert isinstance(files, dict), "build-meta.json files must be {relative: sha256}"
    assert files, "prebuilt manifest lists no files"
    assert "index.html" in files
    for relative, expected in files.items():
        assert isinstance(relative, str) and not Path(relative).is_absolute()
        assert HEX64.match(str(expected)), f"bad checksum for {relative}"


def test_manifest_checksums_match_the_prebuilt_files():
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    for relative, expected in metadata["files"].items():
        path = PREBUILT / relative
        assert path.is_file(), f"missing prebuilt file {relative}"
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == expected, f"checksum mismatch for {relative}"


def test_manifest_digest_matches_current_frontend_source():
    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    assert metadata["source_digest"] == ServiceLauncher._frontend_digest(ROOT / "frontend")


def test_launcher_accepts_the_shipped_manifest(tmp_path):
    """Simulate a fresh install: no dist, no build marker, Node unavailable."""
    import launcher as launcher_module

    source = tmp_path / "source"
    (source / "prebuilt").mkdir(parents=True)
    (source / "src").mkdir()
    (source / "src" / "App.jsx").write_text("// source\n", encoding="utf-8")
    digest = launcher_module.ServiceLauncher._frontend_digest(source)

    metadata = json.loads(METADATA.read_text(encoding="utf-8"))
    metadata["source_digest"] = digest
    for relative in metadata["files"]:
        destination = source / "prebuilt" / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((PREBUILT / relative).read_bytes())
    (source / "prebuilt" / "build-meta.json").write_text(json.dumps(metadata), encoding="utf-8")

    service = launcher_module.ServiceLauncher.__new__(launcher_module.ServiceLauncher)
    service.source_frontend = source
    service.frontend_dir = tmp_path / "installed"
    service.frontend_dist = service.frontend_dir / "dist"
    service.frontend_dir.mkdir()
    service.launch_log_path = None
    assert service._prepare_from_prebuilt(digest, "http://127.0.0.1:8000", "key") is True
    assert (service.frontend_dist / "index.html").is_file()
