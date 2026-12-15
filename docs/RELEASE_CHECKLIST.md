# Release checklist — Ultron/Zora

**Status: code complete for Phases 1-10, not yet validated on the target PC.** Run this list on the real Arch + XFCE machine before calling anything "released".

## Automated gates (run in the sandbox)
- [ ] `TZ=Asia/Kolkata .venv/bin/python -m pytest -q` passes.
- [ ] `cd frontend && npx vitest run` passes.
- [ ] `VITE_API_URL=http://127.0.0.1:8000 npm run build` succeeds.
- [ ] `python scripts/check_bundle_budget.py` passes and the prebuilt digest matches.
- [ ] Six-size mocked browser run passes (`/home/user/ui_review/refined_interactions.py`).

## Data and secrets
- [ ] `.env` and the local token file are `0600` and never committed.
- [ ] No provider key, token, path or conversation text in logs, screenshots or docs.
- [ ] Back up `data/` and `.env` before upgrading; verify rollback.

## Device gates
- [ ] Complete `docs/ARCH_XFCE_QA_MATRIX.md` by hand.
- [ ] Real provider key configured and one real reply observed (not mocked).
- [ ] Memory pause/auto-learn/retention tested with real turns.
- [ ] Visual memories stored and deleted locally.
- [ ] Local token pairing tested with a wrong token rejected.

## Honesty gates
- [ ] UI never claims a tool ran without a real result.
- [ ] Offline/no-key state says so.
- [ ] "Arch/XFCE tested" is claimed only after the matrix is filled.
- [ ] Remote pairing is described as partial (no call, no mobile app, no E2EE).

## Rollback
- [ ] Previous `data/` backup restores and the app starts.
- [ ] `security.require_auth` can be returned to `false` without data loss.
- [ ] Prebuilt assets can be rebuilt from source with the recorded command.
