# Ultron + Zora: Real Assistant Polish Roadmap

**Primary target:** aapka Arch Linux + XFCE PC. **Date:** 13 December 2026.  
**Approach:** existing Ultron/Zora ko evolve karna; kisi doosre assistant se replace ya sirf demo UI banana nahi. Yeh plan repo/README research aur apne project ke existing code ke inspection par based hai; third-party code ka security audit ya un projects ka real-device test nahi hai.

## 1. Maine aapka goal kaise samjha

Aapko Iron Man ki literal fictional powers nahi, balki unka **experience** chahiye: assistant naturally baat kare, current context samjhe, actual work kare, short useful progress de, action se pehle permission samjhe, result check karke sach bataye, aur aap jab bhi pucho toh current status mil sake. Sirf glowing orb, fake animation, scripted replies ya `Done` bolna kaafi nahi.

- **Ultron:** aapka original focused engineering partner; crisp, observant, practical, thodi dry wit; user ki chosen English/Hindi/Hinglish preference ka respect.
- **Zora:** aapki original calmer, warm study/planning companion; capable tools aur safety same. Zora ko replace, romance/therapist character ya mere Ultron recolour mein reduce nahi karna.
- **Both:** human-sounding conversation ≠ fake sentience or invented emotions; real provider, voice, mic, device and network limitations clear honi chahiye. Neither should fabricate results, memories, certainty or execution.

JARVIS/FRIDAY ke fictional inspiration mein conversational interaction, useful system context, brief updates aur helping Tony operate tools/systems important hain [1](https://en.wikipedia.org/wiki/J.A.R.V.I.S.) [3](https://ironman.fandom.com/wiki/F.R.I.D.A.Y.). Hum *interaction principles* adapt karenge, character voices, dialogue, trademarked visual assets ya unrealistic fictional capabilities copy nahi karenge.

## 2. Online research — kya useful hai, kya caution hai

| Reference | Project ki own description / relevant idea | Ultron ke liye decision |
|---|---|---|
| [OpenUltron](https://github.com/codeWithNitish01/OpenUltron) | README local wake/STT, HUD state, tool progress, cloud + local fallback describe karti hai. Windows desktop orb/PC control targeted; server/HUD Linux par described. Apache-2.0. [1](https://github.com/codeWithNitish01/OpenUltron) | Real voice pipeline, local-vs-cloud stages, state-driven orb, latency measurement se seekho. **Windows desktop behavior ko XFCE compatible assume nahi karna.** Original source ko replace nahi karna. |
| [Roamies](https://github.com/KenKaiii/Roamies) | Presence, voice, reminders, tool feedback aur Linux beta. Its README describes a Hyprland-specific Linux hands helper, not universal XFCE automation. AGPL-3.0. [1](https://github.com/KenKaiii/Roamies) | Calm desktop presence aur feedback ideas useful; no direct code/assets copying. XFCE-specific implementation/test independently. |
| [Friday](https://github.com/alimaandev/Friday) | Repository describes compact/full modes, tool-call tracking, voice personalities and privacy controls. MIT. [1](https://github.com/alimaandev/Friday) | Compact mode + visible control ideas. README security/offline claims independently verify karne honge; do not label Ultron offline/private until every data path actually enforces it. |
| [friday-ai](https://github.com/ayazmirza54/friday-ai) | Repo describes a permissioned tool layer, plan visualization, local API token and voice loop; primary target Windows, Linux use described. [6](https://github.com/ayazmirza54/friday-ai) | Approval lifecycle, authenticated local channel and cancellation semantics study karna; README claims are not a security audit. |

The exact OpenUltron link above is the matching project I found; if you meant a different GitHub repo, send its link. Reference claims aren't independently verified or performance promises. External code copied only after explicit license/dependency/compatibility review; until then ideas only. No new third-party code/assets copied in this polish pass.

## 3. Honest starting point — existing work vs missing

| Area | In current project | Important gap |
|---|---|---|
| Identity and language | Original Ultron + Zora personality files; Ultron reply preference; voice recognition locale setting. | Real-provider conversation quality and Hindi/Hinglish/English accent behavior not manually verified; Zora must retain her voice/identity. |
| Work feedback | Existing `live_progress.py`, event broadcasts, spoken slow-step preambles, session-filtered action timeline, orb state and Stop paths. | Events are partial and not a durable mission; first turn can miss updates, disconnect can leave a stale state, and tool success is not necessarily job completion. Not all routes emit the same telemetry. |
| Voice | Existing browser voice hook and Edge TTS pipeline, pause/interrupt machinery. | Not proven on your microphone, PipeWire/PulseAudio, browser or Arch XFCE. Offline STT/TTS is **not** implemented by this plan. |
| Memory | Existing session/project-scoped memory and existing correction/forget/export controls. | Recall/provenance consistency, owner review and privacy controls still require end-to-end tests; no global memory pause should be claimed. |
| Developer work | Existing tool registry, guarded path roots, exact confirmation and Code panel/routine preview. | Shared project selector and full plan→diff→approval→tests mission board pending. Natural language 'read only' is not enforcement. |
| Mini | Experimental separate Tk mini, own session, pin request and dashboard open. | Local API currently unauthenticated; no secure production shell, voice, tray, hotkey or full approval UI. Prototype only. |
| Arch XFCE | Existing XFCE app aliases, diagnostic, Arch setup guide and Xvfb smoke. | No actual Arch + XFCE device validation, permission/desktop/monitor/audio tests. |
| Vision | Existing screenshot/vision paths. | Consent/capture/transfer/retention audit remains **separate Phase 7**, not changed without appropriate scope. |

Historical prior baseline: full backend 1303 passed, 1 skipped, 263 subtests with `TZ=Asia/Kolkata`; frontend 174 passed, prior to the latest small polish. Latest targeted checks for the polish are recorded below; do not confuse simulated tests with a real desktop/provider test.

## 4. What makes it feel real

1. **Understand first:** clarify only if the missing choice matters. Remember current context but never invent access to files, screen, audio or memory.
2. **One crisp acknowledgement:** say what will happen only after recognizing the user request; do not claim a tool started because the model said so.
3. **Real progress:** shown/spoken only from observed application events, identified by actual session/task/step. Avoid leaking raw arguments, commands, secrets, paths and private content through spoken status.
4. **Silence when appropriate:** quick work needs no constant chatter. For long work, brief meaningful changes; no repeated 'working on it' spam. Configurable voice/quiet mode and accessible text.
5. **Real control:** stop/cancel/deny/timeout/reconnect have distinct outcomes; if backend could still be working say **unknown/check before retrying**, not 'cancelled' or 'done'.
6. **Verify and conclude:** distinguish accepted, started, reported success, verified, partial, failed, denied, cancelled and unknown. Confirmation does not equal success; process exit does not prove outcome.
7. **Continuity with boundaries:** remember only with existing policy and controls; explain source/recency and ask before saving sensitive context. No fabricated knowing, hidden mic or screen observation.
8. **Personality follows situation:** Ultron short and focused; Zora warm and helpful; both retain agency-independent truth, approval, safety and user preference.

## 5. Illustrative conversations — targets, not current capability promises

### A. One-step desktop action
**You:** 'Ultron, open the project folder.'  
**Ideal:** 'Which project? I have two configured.' → user chooses → tool actually starts → 'Folder opened' only if the tool reports it. If launch was merely requested: 'I sent the open request; I couldn't confirm the window appeared.'

### B. Multi-step coding mission
**You:** 'Inspect this project and fix the failing test.'  
**Ideal:** identify configured root → read allowed files → show findings and exact proposed change → request the appropriate approval → apply only after consent → run user-selected allowed tests → report exact test count/command/outcome. If a command times out, avoid claiming failure/completion if still unknown. No project edits in read-only mode, enforced server-side.

### C. Follow-up and memory
**You:** 'Kal wali plan continue karte hain.'  
**Ideal:** retrieve only relevant allowed memory/session data; 'Mujhe kal ke plan mein do tasks dikh rahe hain; pehle wala continue karein?' If no reliable record: 'Mujhe woh plan nahi mil raha—ek hint doge?'

### D. Zora support
**You:** 'Mujhe padhne ka mann nahi hai.'  
**Ideal Zora:** 'Samajh sakti hoon. Do minute ka easiest part try karein? Main plan chhota kar deti hoon.' No diagnosis, coercion, hidden actions or false feeling/memory.

### E. Stop / uncertain action
**You:** 'Stop.'  
**Ideal:** 'Stop request bhej diya. Jo step already start hua tha, uska outcome check kar raha hoon.' Then report confirmed cancellation or unknown. Never retry a potentially side-effecting action automatically.

### F. Screen vision later
**You:** 'Is screen mein kya hai?'  
**Ideal after Phase 7:** show what is captured, select area/window as supported, preview, identify if/where the image leaves the device and get explicit outbound consent where required. Cancel means no unintended transfer. Existing current capability must first be traced; do not assume this ideal is implemented.

## 6. Phased implementation — built on existing Phases 1–7

These are **next subphases**, not a claim that prior Phases 1–6 passed all their exit gates.

### P0 — Baseline & Arch/XFCE acceptance
**Do:** freeze current snapshot; record Python/browser, X11 vs Wayland, mic/audio routes, configured ports and provider setup without sharing keys; verify launch, degraded mode, permissions, Stop, full regression. Enumerate which features actually work on XFCE.  
**Code:** `start_ultron.sh`, `launcher.py`, `desktop/doctor.py`, `docs/ARCH_XFCE_GUIDE.md`, existing tests.  
**Exit:** reproducible install + startup, data preserved, actual X11/Wayland and hardware limitations documented; no untested 'all supported' badge.

### P1 — Conversational personality polish
**Do:** review `personalities/ultron.md` and `zora.md`, `conversation_preferences.py`, conversation orchestration and prompts; separate interaction style from policy; add succinct speech vs detailed typed response options; user-controlled language and concise/normal style; improve clarification and acknowledge only verified context.  
**Tests:** English/Hindi/Hinglish, personality switch consistency, difficult emotions, tool failure, unknown memory, injection and tone. Use human review + scripted quality scenarios, not just strings.  
**Exit:** Ultron remains Ultron, Zora remains Zora; neither invents actions/memories or overwhelms user.

### P2 — Truthful live action/status (priority)
**Do:** define versioned action/task event contract with session, task, step IDs, sequence/time, explicit state and bounded safe human-facing label. Adapt existing `live_progress.py`, orchestrator, WebSocket and `actionTimeline.js`; report only verified transitions. Capture durable state only after explicit storage design; restore safely after refresh; warn when disconnected. Correlate approval/cancel/resume; prevent stale/out-of-order events. No raw secrets, private text or tool arguments in notifications.  
**Controls:** concise progress, optional speech, rate limiting and quiet hours; text always accessible. No background microphone/screen added.  
**Tests:** first turn, simultaneous sessions, duplicate/out-of-order events, failure, approval denial, Stop, backend crash, reconnect, timeouts, long-running subprocess, unknown outcome, privacy and accessibility.  
**Exit:** each shown or spoken step traces to a real event; if lifecycle is unknown, UI says unknown; no other session's progress spoken.

### P3 — Natural voice reliability on Arch + XFCE
**Do:** measure current Chrome/Edge browser pipeline from wake→STT→request→first response→TTS; select device/input/output when technically available, clear consent and listening indicators, pause/resume/barge-in, text fallback. Verify English/Hindi/Hinglish with your actual mic; do not promise mixed-language recognition from one locale. Explore optional local wake/STT/TTS separately with benchmarks, model licensing and device suitability.  
**Files:** `frontend/src/hooks/useVoice.js`, `AppShell.jsx`, `App.jsx`, `backend/app/voice/`, existing speech tests.  
**Exit:** reliable real-device start/stop/interruption, permission errors and offline/degraded states; explicit test matrix with actual browser/device. A local LLM alone does not make STT/TTS or services local.

### P4 — Context, memory & helpful proactive updates
**Do:** improve explicit scoped recall, edit/forget/export, show why a memory was used and uncertainty; use existing tasks/reminders/calendar rather than invented tasks; opt-in reminders and quiet hours with user-visible controls. No continuous spying or compulsive notifications.  
**Exit:** isolation, sensitive data/retention tests, deny/forget works as specified; no imagined stored fact.

### P5 — Developer Mission completion
**Do:** server-validated active project selector shared by chat, coding, memory where appropriate; clearly show canonical root; separate inspection-only enforceable mode; show ordered real steps, findings, proposed diff, exact approval, apply and chosen test output. Routines show preview + per-step outcomes with stop, no blind retries.  
**Existing areas:** `path_guard.py`, coding orchestration, `DeveloperMission.jsx`, tools and approval registry.  
**Exit:** temporary repos; read-only produces no project change; deny/stale approval cannot apply; projects isolated; exact tests and result reported. Preserve any existing safeguards and permissions; no unapproved push.

### P6 — Secure Arch/XFCE companion
**Do:** first threat model and authenticated local transport for all relevant requests, origin/host checks and credential lifecycle, including websockets and shell. Prefer system-supported IPC design after feasibility test; protect secrets/tokens and do not assume CORS/localhost == auth. Reuse session and dashboard behavior deliberately. Add tray/shortcut/pin only where XFCE supports and user opts in; keyboard-accessible approval UI, lifecycle/reconnect, single voice listener and text fallback.  
**Exit:** real XFCE window-manager, key focus, scaling/multi-monitor, audio, crash/restart and unauthorized-local-client scenarios. Current unauthenticated mini remains experimental, not a security-complete release.

### P7 — Vision: separate approval and privacy milestone
**Do only when ready:** audit current screenshot/vision paths, inspect local storage, outbound provider transfer, preview and explicit consent. User-controlled scope, deletion and clear failure states. Overlay grounding accuracy testing if desired; guidance does not authorize computer control.  
**Exit:** deny/cancel has no unintended transfer; data retention and provider status visible; actual hardware tests. No silent always-on capture.

### P8 — Stability, performance & release
**Do:** isolate slow code without changing safety semantics; type/lint/test critical boundaries, profile real startup/first speech/tool latency, fix race conditions, allow recovery/backups and documented migrations; package Arch-compatible builds and dependency licenses.  
**Exit:** full suite + integration + real-machine checklist, transparent release notes, documented known limitations and rollback. No fake speed or guaranteed free/cloud/offline claims.

## 7. Initial polish delivered with this plan

1. **Correct routine progress:** preview now says `Previewing the routine`, not `Starting ...`. This is copy/state correctness only; it does not modify the routine runner's approval policy.
2. **Avoid cross-session spoken progress:** broadcast progress is accepted only for the known exact session, with an explicit boolean for speech. Missing/other-session progress is ignored. **Tradeoff:** an initial progress line may be missed before the current session ID becomes known; correct first-turn correlation belongs in P2.
3. Added/updated focused tests; no third-party code copied, no model/voice change, no GitHub push, no new vision or auth claim.

**Latest verification:** 174 frontend tests passed, 80 selected backend tests passed, targeted Ruff passed and frontend production build/prebuilt regenerated. Prior full backend suite: 1303 passed, 1 skipped, 263 subtests with Asia/Kolkata timezone, **before this polish**. Real microphone, provider and Arch XFCE behavior remain unverified.

## 8. Suggested order and decisions

Start P0 and P2 together (reliable observable truth), then P1 and P3 (conversation and voice feel), followed by P5/P4. P6 needs an explicit security design; P7 stays separately scoped. Order can be adjusted after your preference. Each subphase should ship code + tests + usage + real limits before starting the next.

For voice/local-model feasibility, the useful details to provide later are your **CPU, RAM, GPU/VRAM, XFCE X11 or Wayland session, preferred browser, and whether cloud APIs are acceptable**. Do not send API keys or private files.

## Sources / scope

- [1](https://github.com/codeWithNitish01/OpenUltron) OpenUltron README, Apache-2.0 project, as observed 13 Dec 2026.
- [1](https://github.com/KenKaiii/Roamies) Roamies README, AGPL-3.0, including Linux constraints; earlier local reference inspected.
- [1](https://github.com/alimaandev/Friday) Friday repository README, MIT, feature descriptions.
- [6](https://github.com/ayazmirza54/friday-ai) friday-ai repository README/commit description.
- [1](https://en.wikipedia.org/wiki/J.A.R.V.I.S.) J.A.R.V.I.S. fictional context.
- [3](https://ironman.fandom.com/wiki/F.R.I.D.A.Y.) F.R.I.D.A.Y. fan wiki; descriptive secondary source, not software specification.

These are external descriptions, not audited guarantees. No repository instructions were executed and no reference project code was copied for this pass.
