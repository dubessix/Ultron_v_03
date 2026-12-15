# Phase 3 & 4 — Voice, Orb and Today

This build includes the previous Phase 1 & 2 changes as well. It does not replace the existing Ultron / Zora backend, personality prompts for Zora, dashboard or memory store.

## Phase 3: state and orb

- The orb and core label now use one observed-state selector. Pending approval, actual speech, processing, voice errors, wake/listening and reconnecting have clear priorities; a stale listening state does not override ongoing speech or work.
- Existing tool progress can move the display from thinking to working. The UI does not claim that underlying work has finished until existing result handling reports it.
- Settings → Orb animation can reduce motion for this browser. The system reduced-motion setting is also respected. This is a visual preference, not a microphone permission.
- Existing separate Stop speech and job-stop controls remain. No new microphone recording or audio analysis has been added. The orb does **not** measure speech amplitude; its speaking animation is a state animation.

## Phase 4: Today & memory

- Open the **Today** tab in Visual Hub. It uses existing read-only task, calendar and reminder tools; each card reports source availability and the local refresh time. Errors or invalid responses are displayed as unavailable, not zero.
- Calendar shows events starting today in the browser's local time; task list covers returned projects; the existing reminder source returns at most 50 records. The panel fetches no weather/news by itself. Existing briefing, weather and memory widgets can be toggled from it; opening those widgets can trigger their own existing behavior and network calls.
- The existing project-scoped memory widget already offers search, correction, forget and export. This release clarifies that redaction is best-effort and memory deletion does not erase chat history or backups. It does **not** add a global pause-all-memory control, delete conversations, change memory storage, or claim that all sensitive data is automatically removed.

## Verification and remaining work

- Frontend build and automated UI tests can be run with `cd frontend && npm ci && npx vitest run && npm run build`.
- On this run all 172 frontend tests passed; 61 selected backend tests passed. A full backend run did not complete within the sandbox timeout; an existing date-sensitive test failed around midnight under the sandbox timezone but passed on re-run with `TZ=Asia/Kolkata`. Do not interpret this as a fully green current backend suite.
- Real microphone, browser speech, Hindi pronunciation, playback, screen size, and Windows/Linux behavior need acceptance on your own hardware. Automatic active-project detection, configurable quiet hours and a true global memory pause remain future work.
- No project code was pushed to GitHub. Excluded dependencies/caches and private runtime data are not part of the deliverable ZIP.
