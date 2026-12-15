#!/usr/bin/env bash
# Optional experimental mini: never starts/stops the backend.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
if [ ! -x "$ROOT/.venv/bin/python" ]; then
    echo "Ultron's Python environment is missing. See docs/ARCH_XFCE_GUIDE.md."
    exit 1
fi
if ! "$ROOT/.venv/bin/python" -c 'import tkinter' >/dev/null 2>&1; then
    echo "Tkinter is not available in the Ultron Python environment. See docs/ARCH_XFCE_GUIDE.md."
    exit 1
fi
exec "$ROOT/.venv/bin/python" -m desktop.companion "$@"
