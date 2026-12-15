#!/usr/bin/env bash
# Ultron — Arch Linux + XFCE installer (one command, explicit steps).
#
# This script is reviewed and idempotent: it never deletes data, never
# overwrites an existing .env, and never runs pacman unless you pass
# --xfce-deps. Run with --dry-run first to see exactly what it will do.
#
# Usage:
#   bash scripts/install_arch.sh --dry-run
#   bash scripts/install_arch.sh
#   bash scripts/install_arch.sh --xfce-deps --reinstall-venv
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

DRY_RUN=0
REINSTALL_VENV=0
XFCE_DEPS=0
ALLOW_NON_ARCH=0
ASSUME_YES=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --reinstall-venv) REINSTALL_VENV=1 ;;
    --xfce-deps) XFCE_DEPS=1 ;;
    --allow-non-arch) ALLOW_NON_ARCH=1 ;;
    --yes|-y) ASSUME_YES=1 ;;
    -h|--help)
      sed -n '2,14p' "${BASH_SOURCE[0]}"
      exit 0
      ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

say()  { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[!]\033[0m %s\n' "$*"; }
die()  { printf '\033[1;31m[x]\033[0m %s\n' "$*" >&2; exit 1; }
run()  { if [ "$DRY_RUN" -eq 1 ]; then printf '  $ %s\n' "$*"; else "$@"; fi; }

# ---------------------------------------------------------------- preflight
say "Ultron installer — $ROOT"
if [ "$DRY_RUN" -eq 0 ] && [ "$ASSUME_YES" -eq 0 ]; then
  printf 'This creates a local venv, installs Python deps and prepares the UI.\n'
  printf 'It does NOT touch your data or .env. Continue? [y/N] '
  read -r answer
  case "$answer" in y|Y|yes|YES) ;; *) echo "Aborted."; exit 0 ;; esac
fi

if command -v pacman >/dev/null 2>&1; then
  say "Arch package manager detected."
elif [ "$ALLOW_NON_ARCH" -eq 1 ]; then
  warn "pacman not found; continuing because --allow-non-arch was passed."
else
  die "This installer targets Arch Linux. On other systems use the matching setup script, or pass --allow-non-arch after review."
fi

command -v python3 >/dev/null 2>&1 || die "python3 is required."
PY_MAJOR="$(python3 -c 'import sys;print(sys.version_info[0])')"
PY_MINOR="$(python3 -c 'import sys;print(sys.version_info[1])')"
say "python3 $PY_MAJOR.$PY_MINOR"
if [ "$PY_MAJOR" -ne 3 ] || [ "$PY_MINOR" -lt 11 ]; then
  warn "Ultron is developed on Python 3.13; older 3.x may fail on pinned deps."
fi
command -v git >/dev/null 2>&1 && say "git present" || warn "git not found — Git features will be unavailable."

NODE_OK=0
if command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
  NODE_OK=1
  say "node $(node --version) / npm $(npm --version)"
else
  warn "node/npm not found — the bundled prebuilt UI will be used (no rebuild)."
fi

# ---------------------------------------------------------------- venv + deps
if [ "$REINSTALL_VENV" -eq 1 ] && [ -d ".venv" ]; then
  warn "--reinstall-venv: removing existing .venv"
  run rm -rf "$ROOT/.venv"
fi

if [ ! -x ".venv/bin/python" ]; then
  say "Creating virtual environment (.venv)"
  run python3 -m venv "$ROOT/.venv"
else
  say ".venv already present — reusing it."
fi

say "Installing Python dependencies (requirements.txt + constraints.txt)"
run "$ROOT/.venv/bin/python" -m pip install --upgrade pip
run "$ROOT/.venv/bin/python" -m pip install -r "$ROOT/requirements.txt" -c "$ROOT/constraints.txt"

say "Initializing runtime files (creates .env template only if absent)"
run "$ROOT/.venv/bin/python" -m backend.app.cli setup

# ---------------------------------------------------------------- frontend
if [ "$NODE_OK" -eq 1 ] && [ -f "$ROOT/frontend/package-lock.json" ]; then
  say "Building the frontend and refreshing the bundled prebuilt assets"
  run bash -c "cd '$ROOT/frontend' && npm ci && VITE_API_URL=http://127.0.0.1:8000 npm run build"
  run "$ROOT/.venv/bin/python" - <<'PYEOF'
import hashlib, json, pathlib, shutil, sys
sys.path.insert(0, ".")
from launcher import ServiceLauncher
dist, pre = pathlib.Path("frontend/dist"), pathlib.Path("frontend/prebuilt")
for item in pre.iterdir():
    (shutil.rmtree(item) if item.is_dir() else item.unlink())
# Must match launcher._prepare_from_prebuilt: {relative_path: sha256}.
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
PYEOF
  run "$ROOT/.venv/bin/python" "$ROOT/scripts/check_bundle_budget.py"
else
  if [ -f "$ROOT/frontend/prebuilt/index.html" ] && [ -f "$ROOT/frontend/prebuilt/build-meta.json" ]; then
    say "Using the bundled prebuilt UI (already present)."
    run "$ROOT/.venv/bin/python" "$ROOT/scripts/check_bundle_budget.py"
  else
    die "No prebuilt UI and no node/npm. Install Node.js or restore frontend/prebuilt."
  fi
fi

# ---------------------------------------------------------------- xfce extras
XFCE_PKGS=(thunar xfce4-terminal xfce4-settings-manager xfce4-screenshooter xflock4 libnotify)
if [ "$XFCE_DEPS" -eq 1 ]; then
  say "Installing optional XFCE helper packages with pacman (needs sudo)"
  run sudo pacman -S --needed "${XFCE_PKGS[@]}"
else
  say "Optional XFCE helper packages (not installed automatically):"
  printf '  %s\n' "${XFCE_PKGS[*]}"
  printf '  Install with:  sudo pacman -S --needed %s\n' "${XFCE_PKGS[*]}"
  printf '  Or re-run this script with --xfce-deps.\n'
fi

# ---------------------------------------------------------------- verify
say "Verifying the installation"
run "$ROOT/.venv/bin/python" -m backend.app.cli start --check
run "$ROOT/.venv/bin/python" -m desktop.doctor

cat <<'NEXT'

============================================================
INSTALL COMPLETE — next steps (you do these on the machine)
============================================================
1. Edit your provider key:
     nano "$ROOT/.env"        # add at least one real key
2. Start Ultron:
     ./start_ultron.sh
3. Open the dashboard URL printed by the launcher and allow the microphone.
4. Optional: bind push-to-talk (asks permission, never automatic):
     .venv/bin/python -m backend.app.cli pushtotalk bind
5. Optional: local token protection (recommended on shared networks):
     set security.require_auth: true in config.yaml, then restart
6. Fill the device checklist by hand:
     docs/ARCH_XFCE_QA_MATRIX.md

Honest limits: this installer verifies files and commands, not audio,
microphone, tray, hotkey or provider reachability. Those need the real PC.
============================================================
NEXT

if [ "$DRY_RUN" -eq 1 ]; then
  warn "Dry run — nothing was changed. Re-run without --dry-run to install."
fi
