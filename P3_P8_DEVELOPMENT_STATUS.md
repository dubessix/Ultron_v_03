# P3–P8 integration and verification status — partial, not a release

This is a work-in-progress integration, **not a claim that every roadmap phase is complete or bug-free**. Back up existing configuration, `.env` and data before trying it. Do not expose the service to an untrusted network or use it with sensitive data while the security gaps below remain. No GitHub push was made.

## Tests performed on this revision

- Full backend: `TZ=Asia/Kolkata .venv/bin/python -m pytest -q` — **1428 passed, 1 skipped, 263 subtests passed**. One earlier full rerun found a stale screenshot menu assertion; updated it to check the separate approval/transfer wording and reran the entire suite successfully.
- Full frontend: `npx vitest run` in `frontend` — **189 passed across 33 files**. Tests use mocks/jsdom, not physical devices or real external providers.
- Earlier full-run failures in screenshot/voice expectations and frontend mocks/queries were addressed, plus project-switch/voice tests and targeted safety tests. Tests include mocked screenshot denial, changed-image/race checks, project root validation, confirmation and frontend project selection; they are not a comprehensive security assessment.
- `npm run build` passed; bundled `frontend/prebuilt` was refreshed for default `http://127.0.0.1:8000`, with source digest `45a0ad1f3b11f9db683b37a9c12b6508aed1edd00c391d898c1e0e3de1e4dc0b`. Launcher/prebuilt and P3–P8 targeted backend tests: **20 passed** after rebuilding.
- Targeted Ruff on touched safety files and tests passed; `bash -n` passed for launch/Arch scripts. This is not a whole-project lint or dependency/security audit.
- Sampler smoke: own process yielded an RSS/CPU JSON sample, invalid duration exited 2, and nonexistent PID reported unavailable. This does **not** measure Ultron idle usage or establish performance.

## Toolbox and personality readiness checks (latest)

- All **83/83** registered tool classes loaded, returned locally JSON-serializable schema transformations, and unwrapped through the universal `use_tool` dispatcher in an offline test. This test did not execute those 83 tools, validate arguments for real tasks, exercise external services, or establish that a real model will choose them correctly. Earlier mocked multi-step routing tests also passed.
- The lazy registry remains intact. Hindi and Hinglish keyword hints were added for a few common weather, memory, reminder and music phrases, including Devanagari. These are hints rather than authorization or comprehensive language understanding; model behavior remains unverified with a live provider.
- Prompt guidance was adjusted to avoid silently creating calendar entries for mentioned dates and blindly retrying uncertain side effects. These are model instructions, not security enforcement. Ultron and Zora remain distinct, with care expressed as supportive behavior, not a claim of genuine feelings.
- The existing Settings panel covers language, voice diagnostics, progress and animation. The requested complete settings hub and secure key-management UI are **not implemented**. Do not enter secrets into an unauthenticated API.

## P3 — voice: partial

Settings has on-demand browser-visible audio-device listing and last successful voice-chat HTTP round-trip. Device enumeration neither requests mic permission nor selects input; browser labels can be hidden. HTTP round-trip excludes recognition, wake detection, playback and unsuccessful attempts. Browser recognition may be remote. Existing controls and text fallback remain, but actual mic permissions, audio routing, interruption, latency and Arch/XFCE browser behavior need on-device validation. Full voice acceptance and device selection remain open.

## P4 — context and memory: partial

Some meaningful conversation turns are still automatically saved to episodic memory under existing logic; there is no complete opt-in enforcement. Prompt guidance asks the AI before explicitly saving a newly mentioned personal fact, but that is not a code-enforced privacy guarantee. Backend-reported provenance appears for typed/voice turns where available: it indicates context supplied, not model use or truth. Existing scoped memory UI remains independently scoped. Complete per-project isolation, opt-in proactive behavior, retention, deletion across history/backups and real end-to-end checks remain open.

## P5 — developer mission: partial

The Code panel can request validated configured project IDs and select one for subsequent browser chat/voice, beginning a new visible session. Switching is blocked during active work, speech or pending confirmation. Independent widgets may retain their own scope. `/api/projects` is unauthenticated and can expose configured paths. This is not a read-only sandbox, a complete diff/approval/test workflow, or guaranteed project isolation. Do not rely on it for isolation.

## P6 — local authenticated transport and XFCE companion: not implemented

The experimental mini and HTTP/WebSocket API remain **unauthenticated**. Loopback, CORS and session/project identifiers are not authentication. Use only on a trusted single-user machine and do not expose it to untrusted networks; local untrusted processes may still access it. Broad default access/terminal policies are powerful. Pairing, credentials, authorization, host/origin protections, unauthorized-client tests and actual XFCE tray/focus/scaling/lifecycle work remain. See `docs/LOCAL_TRANSPORT_SECURITY_DESIGN.md`.

## P7 — screenshot and vision: partial, security-sensitive

The registry flow requires distinct approvals for local screenshot capture and analysis of an existing image, and rejects combined capture plus analysis. Approval discloses Gemini transfer and local persistence. Within that flow, a bounded image's SHA-256 is displayed/bound to approval, rechecked at confirmation and before provider transfer. Mocked tests cover denial, changed bytes and a file-swap race; they do not prove all paths safe. **Direct internal invocation with a caller-supplied digest can bypass the registry**, and there is no built-in visual preview, guaranteed deletion, provider-retention control or comprehensive audit of vision paths. Review images externally; do not use on sensitive images until security review is complete.

## P8 — packaging, recovery and performance: partial

Prebuilt assets are refreshed, progress/history and recovery have automated coverage, and an opt-in PID sampler exists. Process RSS can double-count shared pages, CPU is per core, and browser children need separate PIDs. Real idle/startup/voice measurements, real Arch/XFCE QA, release/rollback rehearsal, accessibility and dependency-license/security review remain outstanding. Successful automated suites do not prove actual OS, hardware or external-provider behavior.

## Tool examples

`TOOL_CATALOG_EXAMPLES_HINGLISH.md` inventories all 83 static registered IDs, their intended menu behavior and illustrative calls, plus synthetic data examples and caveats. It is not evidence that all tools or providers were executed successfully. Use temporary dummy inputs; examples involving writes, shell, browser, deletion, Git or cloud transfer can have real effects.
