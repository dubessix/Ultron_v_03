# Phase 5 + 6 — incremental prototype notes

Status: **started, not complete**. This builds on Phases 1–4, not a replacement application. Earlier notes still apply.

## Phase 5: Developer Mission foundation
- Dashboard → Visual Hub → **Code**: Git status for an entered folder through the existing `git_status` tool; the coding widget remains available. The folder field is only for Git status: it does **not** change the chat's active project root.
- Load routine names and preview up to 20 entries applicable on the current OS. It shows labels/tool IDs and approximate permission classification, not argument values. Labels themselves come from user-controlled YAML and may contain sensitive information. Invalid/non-applicable entries are skipped as the runner does. Preview does not run routine steps, but the existing loader creates the default `routines.yaml` if absent. The file can change after preview; validation, permissions and other policies are applied at execution. A preview is not an approval or a security guarantee. Low-risk routine steps may run immediately; the current runner skips approval-requiring steps.
- **Not yet built/verified:** active project selector shared with chat, real mission board and ordered action state, full inspect→findings→diff→approval→apply→tests workflow, end-to-end read-only/rejected diff/project isolation exit gates, comprehensive per-step policy and retry verification. Existing coding/file/terminal flows and approvals remain separate and unchanged. A natural-language request for read-only work is not a technical enforcement mechanism.

## Phase 6: experimental desktop feasibility prototype
This is a separate, optional **Python/Tk mini window**, not a production shell or Tauri release. It is text-only and intended for a single trusted local user/machine. It has a compact window, Ultron/Zora session switch, a pin request to the window manager, and a button opening the existing dashboard. Existing backend must already be running; it does not launch, monitor, reconnect to or shut down backend services. It creates its own session; opening the dashboard does not automatically open that session. Closing the mini does not stop an in-flight backend job.

**Security limitation:** this prototype uses the existing unauthenticated local HTTP API; localhost and a health response do not authenticate the backend or protect against malicious local users/processes. Do not use it on an untrusted/shared machine or when an unknown process may own the port. It does not modify server binding, CORS, auth or existing policy. Normal chat requests can run the backend's existing tools and may make changes or contact configured services. The client does not submit an approval token; when a response contains a pending confirmation, it attempts to cancel it. Cancellation may fail and earlier steps may already have run. For full approval controls use the dashboard and review any prior action before retrying. No security audit or unauthorized-local-access exit gate is claimed.

### Try locally (experimental)
1. Install/run Ultron normally using the existing project instructions; verify the trusted backend and dashboard are running on loopback.
2. In a **local graphical desktop session**, from the project root run:
   ```bash
   python -m desktop.companion
   ```
   If needed use the project's Python environment instead. Tkinter is required (Linux distributions may need their system Tk package). For non-default local ports, e.g. `python -m desktop.companion --api-port 8000 --ui-port 5173`. Use your actual configured ports. Confirm the security warning only if you trust the machine/backend.
3. Use the existing browser dashboard for voice and approval controls. Provider configuration, provider access and a working local backend are prerequisites for chat. Pin behavior depends on the desktop/window manager.

No tray, global hotkey, voice capture, spoken output, floating click-through orb, authenticated IPC, installer, primary-OS device QA, accessibility certification, DPI/multi-monitor, focus, or crash/reconnect QA is implemented/verified. Screen vision/Phase 7 was not changed.

## Verification in this workspace
- Frontend: `npx vitest run` **174 passed** in 31 files; production build passed; prebuilt bundle regenerated for default loopback backend. Tests use mocks and do not prove actual provider/voice/desktop behavior.
- Selected backend tests: **77 passed**, including routine/stop, prototype and selected existing phase regression tests. Prototype HTTP transport tests use mocks; no full live-backend integration or real graphical session was tested. Full current backend suite not re-run to completion; a previous run timed out after a timezone-sensitive failure (see Phase 3/4 notes).
- Targeted Ruff on changed routine, desktop and new Python test files passed; Python compile and CLI help succeeded. No display available in this environment; actual desktop, OS, pin, dashboard handoff, mic and provider behavior remain unverified.
- No GitHub push. No new screen capture/vision behavior.
