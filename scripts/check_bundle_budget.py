"""Phase 9: fail the build if the prebuilt main bundle exceeds its budget.

Usage: python scripts/check_bundle_budget.py [path-to-prebuilt]
Budgets are deliberately modest; they are a tripwire, not a performance proof.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREBUILT = ROOT / "frontend" / "prebuilt"
MAIN_BUDGET_BYTES = 500 * 1024  # raw JS, before gzip
TOTAL_BUDGET_BYTES = 1_500 * 1024


def main() -> int:
    prebuilt = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else PREBUILT
    assets = prebuilt / "assets"
    if not assets.is_dir():
        print(f"No prebuilt assets at {assets}; run the frontend build first.")
        return 2
    js = [path for path in assets.glob("*.js")]
    if not js:
        print("No JS assets found.")
        return 2
    main_js = max(js, key=lambda path: path.stat().st_size)
    main_size = main_js.stat().st_size
    total = sum(path.stat().st_size for path in assets.iterdir() if path.is_file())
    meta_path = prebuilt / "build-meta.json"
    digest = ""
    if meta_path.exists():
        try:
            digest = json.loads(meta_path.read_text(encoding="utf-8")).get("source_digest", "")
        except (OSError, ValueError):
            digest = ""
    print(f"main JS: {main_js.name} {main_size} bytes (budget {MAIN_BUDGET_BYTES})")
    print(f"assets total: {total} bytes (budget {TOTAL_BUDGET_BYTES})")
    print(f"source digest: {digest or 'missing'}")
    failed = False
    if main_size > MAIN_BUDGET_BYTES:
        print("FAIL: main JS exceeds budget.")
        failed = True
    if total > TOTAL_BUDGET_BYTES:
        print("FAIL: total assets exceed budget.")
        failed = True
    if not digest:
        print("FAIL: build metadata has no source digest.")
        failed = True
    print("budget check: PASS" if not failed else "budget check: FAIL")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
