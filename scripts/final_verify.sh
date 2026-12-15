#!/usr/bin/env bash
# Final pre-install verification — one command, no device needed.
#
#   bash scripts/final_verify.sh
#
# Runs every sandbox-verifiable gate and prints a single summary. It does NOT
# prove audio/microphone/tray/hotkey or real AI replies; those need the PC
# (docs/ARCH_XFCE_QA_MATRIX.md).
set -uo pipefail
cd "$(dirname "$0")/.."

FAILED=0
step() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
fail() { printf '\033[1;31m[x] %s\033[0m\n' "$*"; FAILED=1; }
ok()   { printf '\033[1;32m[ok] %s\033[0m\n' "$*"; }

step "Backend tests"
if TZ=Asia/Kolkata .venv/bin/python -m pytest -q; then ok "backend"; else fail "backend"; fi

step "Frontend tests"
if (cd frontend && npx vitest run); then ok "frontend"; else fail "frontend"; fi

step "Production build"
if (cd frontend && VITE_API_URL=http://127.0.0.1:8000 npm run build); then ok "build"; else fail "build"; fi

step "Refresh prebuilt assets (checksum map)"
if .venv/bin/python - <<'PY'
import hashlib, json, pathlib, shutil, sys
sys.path.insert(0, ".")
from launcher import ServiceLauncher
dist, pre = pathlib.Path("frontend/dist"), pathlib.Path("frontend/prebuilt")
for item in pre.iterdir():
    (shutil.rmtree(item) if item.is_dir() else item.unlink())
files = {}
for src in dist.rglob("*"):
    if src.is_file():
        rel = src.relative_to(dist)
        (pre / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, pre / rel)
        if rel.name != "build-meta.json":
            files[rel.as_posix()] = hashlib.sha256((pre / rel).read_bytes()).hexdigest()
digest = ServiceLauncher._frontend_digest(pathlib.Path("frontend"))
(pre / "build-meta.json").write_text(json.dumps(
    {"api_url": "http://127.0.0.1:8000", "source_digest": digest, "files": files}, indent=1))
print(f"prebuilt: {len(files)} files, digest {digest}")
PY
then ok "prebuilt"; else fail "prebuilt"; fi

step "Bundle budget"
if .venv/bin/python scripts/check_bundle_budget.py; then ok "budget"; else fail "budget"; fi

step "Prebuilt manifest contract"
if TZ=Asia/Kolkata .venv/bin/python -m pytest -q tests/test_prebuilt_manifest.py; then ok "manifest"; else fail "manifest"; fi

step "Install dry-run"
if bash scripts/install_arch.sh --dry-run --allow-non-arch >/tmp/ultron_install_dry.log 2>&1; then
  ok "installer dry-run"
else
  fail "installer dry-run (see /tmp/ultron_install_dry.log)"
fi

step "Installed assets"
if .venv/bin/python -m backend.app.cli start --check; then ok "assets"; else fail "assets"; fi

printf '\n'
if [ "$FAILED" -eq 0 ]; then
  printf '\033[1;32mFINAL VERIFY: ALL GREEN\033[0m\n'
  printf 'Ab PC par: docs/INSTALL_TODAY.md follow karo, phir docs/ARCH_XFCE_QA_MATRIX.md bharno.\n'
else
  printf '\033[1;31mFINAL VERIFY: FAILURES ABOVE\033[0m\n'
fi
exit "$FAILED"
