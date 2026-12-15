# Real-assistant polish pass

## Changed
- Routine preview progress says preview rather than starting the routine.
- Broadcast live-progress display/speech requires an exact known session ID and `speak` must be the boolean `true`; absent/foreign sessions are ignored. Initial first-turn progress may be missed until a session is known. This is not durable tracking, authenticated transport, or a claim that every operation emits events.
- Added tests; existing Ultron/Zora identities, tools, approvals, microphone/screen behavior and mini companion security unchanged.

## Verification
Frontend 174 passed, targeted backend 80 passed, targeted Ruff passed, production frontend build passed. Default-loopback prebuilt bundle regenerated with launcher digest. Before this polish, full backend run with TZ=Asia/Kolkata: 1303 passed, 1 skipped, 263 subtests; the full suite was not rerun after this pass. No actual XFCE hardware, microphone or provider tested. No GitHub push.

Roadmap: `JARVIS_REAL_ASSISTANT_ROADMAP.md`.
