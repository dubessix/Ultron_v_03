# Performance, offline behaviour and budgets

**Status: measured locally in the sandbox, not on the target Arch + XFCE PC.** Numbers below are from this build; re-run the commands to reproduce.

## What is fast by design

- Optional panels lazy-load (`React.lazy`) — Today, Settings, Developer Mission, Fetch Page, Visual Draw.
- Tool registry is lazy: tools JIT-load on first use, keeping idle RAM lower.
- Memory recall is gated (greetings skip embedding) and bounded.
- Board/Visual Hub renders locally; no provider round trip unless you click Create.

## Commands

```bash
# bundle budgets (fails loudly if exceeded)
python scripts/check_bundle_budget.py

# idle process sample (RSS/CPU) — not a benchmark
python -m backend.app.cli sampler --pid <pid> --seconds 5

# full backend / frontend suites
TZ=Asia/Kolkata .venv/bin/python -m pytest -q
cd frontend && npx vitest run
```

## Offline behaviour (honest)

- With no provider key, chat replies say `[Offline] No real LLM provider is configured` — no fake answers.
- Local board, drafts, memory browser, settings, skills catalogue and personas work fully offline.
- Your World works from local data offline; **web picks stay off unless you enable them** and need internet.
- Browser speech recognition may use the browser's own service, so it is not guaranteed offline.
- The UI shows an offline banner when the browser reports no connection; this is not a backend health check.

## Budgets (tripwire, not proof)

- Main prebuilt JS: 500 KiB raw (before gzip).
- All prebuilt assets: 1.5 MiB raw.

Exceeding these fails `scripts/check_bundle_budget.py`. Real perceived speed, startup time and idle RAM/CPU still need measurement on the target PC.
