# Ultron/Zora vs Stonic — baaki gaps ka Phase Plan

**Date:** 13 December 2026 · **Target PC:** Arch Linux + XFCE · **Status (15 Dec 2026):** Phase 1–10 code-complete in sandbox; install path verified end-to-end. Device-only items (audio/mic/tray/hotkey/real provider) honestly left for the PC — see section I.
Yeh list code inspection + live backend/UI check par based hai, andaaza nahi. Stonic ki official claims unki site/policy se li gayi hain; unka humne real device par test nahi kiya.

---

## A. Pehle yeh already milta hai (dobara mat banana)

| Stonic jaisa cheez | Hamare paas | Live status |
|---|---|---|
| Memory local PC par, dekh/sahi/forget, export | Local SQLite, project-scoped, exact confirmation, export | **Kaam karta hai** (UI Memory console) |
| Session continuity | Episodic/session summary local save | **Kaam karta hai** |
| Your World daily picks | `/api/your_world` local memory/machine picks | **Kaam karta hai** (web auto-search nahi) |
| Characters | Ultron + Zora persona, reply language/style | **Kaam karta hai** (custom character nahi) |
| Settings kuch hissa | Language, detail, mic language, audio diagnostics, progress, orb motion | **Kaam karta hai** |
| PC tools | 83 registered tools + widgets | **Registry kaam karta hai** (Skills UI nahi) |
| Visual Hub | Sequential flowchart board | **Kaam karta hai** (full designer nahi) |
| Voice | Browser voice controls + XFCE key binding helper | **Aadha** (global hotkey/tray nahi) |

---

## B. Gaps — sach ka list (code se confirmed)

| # | Gap | Abhi kya hai | Kya chahiye |
|---|---|---|---|
| G1 | **Memory pause / auto-learn switch** | Kuch meaningful turns auto-save hote hain; pause ka koi code nahi (`grep` se confirm) | Global pause, auto-learn on/off, retention window |
| G2 | **Visual memories + face** | Bilkul nahi | Photo + caption local, face lock (privacy-sensitive) |
| G3 | **Custom character** | Sirf `ultron`/`zora` (router Literal) | Naam, voice, personality text se apna character |
| G4 | **Skills library UI** | `backend/app/skills/` mein sirf md files; core link sirf shortcut | Reviewed capability cards + run + status |
| G5 | **Settings hub** | 4 chhote endpoints; provider keys UI nahi | Ek hub: provider, voice, push-to-talk, remote, privacy |
| G6 | **Push-to-talk / tray / mini** | `cli.py` XFCE key binding set karta hai; ab `pushtotalk listen` (global hotkey) + tray bhi | Global hotkey, tray, mini approval UI |
| G7 | **Visual Hub designer** | Sequential steps only | Branches/sections, export PNG/SVG |
| G8 | **Your World web picks** | Sirf local picks | Memory interests se daily web search, 3 picks, opt-in |
| G9 | **Awareness (pehle bolna)** | Nahi | Opt-in, off-by-default, private window skip |
| G10 | **Remote / mobile** | Nahi | Same character call from phone |
| G11 | **Authenticated transport** | Loopback API/WS **unauthenticated** | Auth + origin/host checks (G5/G10 se pehle) |
| G12 | **Arch/XFCE real validation** | Xvfb smoke only | Asli device: audio, tray, scaling, multi-monitor |

---

## C. Phase plan (priority order)

### Prerequisite 0 — Real LLM provider key
Koi bhi bada gap (G1 auto-learn, G7 designer, G8 web picks, G4 skills) tab kaam karega jab ek real provider key configured ho. Bina key ke yeh features **demo/offline** hi rahenge — jaise abhi chat "[Offline] No real LLM provider…" dikhata hai.
**Action:** user ek temporary key dega (revoke baad mein), hum provider config + secret storage banayenge. Key kabhi code/git mein nahi.

---

### Phase 1 — Memory Hub (sabse Stonic jaisa, sabse pehle)
**Scope:** G1 + G2 (text part) + retention.
- `/api/settings/memory` → `{ paused, auto_learn, retention_days }` (GET/POST, validated).
- MemoryWidget mein: pause toggle, auto-learn toggle, "delete all" exact confirmation, provenance label har memory par.
- Visual memories (text part): photo choose → caption → local store + list/edit/delete. Provider ko photo sirf tab bheje jab user us memory ke baare mein puchhe.
- **Files:** `backend/app/memory/memory_ui.py`, `memory_gate.py`, `router.py`, `frontend/src/components/widgets/MemoryWidget.jsx`, naya `VisualMemories.jsx`.
**Exit:** pause hone par koi nayi memory save na ho (test), forget/delete sahi project scope mein, photo bina consent transfer na ho. Mocked + backend tests.
**Caveat:** photo/face provider privacy alag se chahiye; face lock Phase 2 mein.

### Phase 2 — Character Studio
**Scope:** G3 + face lock (agar user chahe).
- Persona store: `{ id, name, voice, personality_prompt, theme }`; Ultron/Zora ko default rakhna, delete nahi hone dena.
- UI: character cards, "create yours" form, live switch.
- **Files:** `backend/app/personas/` (naya), `router.py`, `frontend/src/components/CharacterStudio.jsx`, `theme/personalityTheme.js`.
**Exit:** custom persona chat mein apply hota hai, Ultron/Zora intact, switch session mein leak nahi karta.

### Phase 3 — Skills Library
**Scope:** G4.
- 83 tools ko category-wise reviewed cards: naam, kya karta hai, risk, run/deny.
- Run → existing approval flow; status real event se.
- **Files:** `backend/app/skills/catalog.py`, `frontend/src/components/SkillsLibrary.jsx`, core link update.
**Exit:** har card ka tool asli registry se match kare, run bina approval na chale.

### Phase 4 — Settings Hub + Provider keys (auth ke baad)
**Scope:** G5, aur G11 ka auth hissa.
- Pehle authenticated local transport (Phase 5 ka core) — phir hi key UI.
- Hub tabs: Provider, Voice, Push-to-talk, Privacy, Memory, About.
- **Files:** `frontend/src/components/SettingsHub.jsx`, `backend/app/security/*`.
**Exit:** key encrypted/local, hub se sab setting persist, auth bypass test fail ho.

### Phase 5 — Secure transport + XFCE companion
**Scope:** G11 + G6.
- Local API/WS ke liye pairing token / origin-host checks; secrets lifecycle.
- Tray + global hotkey (XFCE opt-in), mini approval UI.
- **Files:** `docs/LOCAL_TRANSPORT_SECURITY_DESIGN.md` ko implement, `desktop/companion.py`, `AppShell.jsx`.
**Exit:** unauthorized local client reject, real XFCE par hotkey/tray kaam kare (device test).

### Phase 6 — Visual Hub designer
**Scope:** G7.
- Sequential se aage: branch/section layout, color/label, export SVG/PNG.
- **Files:** `DraftWorkspaces.jsx`, `VisualDraw.jsx`, board tests.
**Exit:** export real file, draft/save/undo intact, provider bina bhi manual board chale.

### Phase 7 — Your World web picks + Awareness
**Scope:** G8 + G9.
- Daily scheduled web search from memory interests (opt-in), 3 picks.
- Awareness off-by-default, private window/password manager skip, opt-in.
- **Files:** `YourWorldPanel.jsx`, naya `awareness` module, scheduler.
**Exit:** off hone par kuch capture/search na ho; picks real sources ke hone chahiye.

### Phase 8 — Remote + real Arch/XFCE validation
**Scope:** G10 + G12.
- Phone se call (auth ke baad), aur poora device acceptance: audio, tray, scaling, multi-monitor, crash/restart.
**Exit:** real device matrix pass, rollback plan.

---

## D. Suggested order (ek line mein)
**Prerequisite 0 (key) → Phase 1 (Memory) → Phase 2 (Character) → Phase 3 (Skills) → Phase 4/5 (auth + Settings + XFCE) → Phase 6 (Visual) → Phase 7 (Your World/Awareness) → Phase 8 (Remote + device QA).**

Har phase ke baad: backend + frontend full regression, build, prebuilt digest, aur mocked browser checks — jaise abhi chalaya hai.

---

## E. Kabhi claim mat karna (honesty rules)
- "AI yaad rakhta hai" — sirf tab jab provider key ho aur auto-learn on ho.
- "Skills chalti hain" — sirf jab real tool run ho, approval ke baad.
- "Private/offline" — jab tak auth + retention audit na ho.
- "Arch/XFCE tested" — sirf asli device par, Xvfb se nahi.

---

## F. Implementation status — 13 December 2026 (Phase 1-5 shipped)

**Phase 1 — Memory Hub: SHIPPED (truthful scope).**
- `/api/settings/memory` GET/POST: `paused`, `auto_learn`, `retention_days` (validated, StrictBool).
- Automatic learning is skipped in the orchestrator when paused or auto-learn is off; an explicit "remember this" still works.
- Retention prune endpoint + "Apply retention now" with inline confirm; explicit/critical memories are never removed by retention.
- Visual memories: local-only photo + caption, 15 MiB, PNG/JPEG/WebP/GIF, SHA-256 bound, project-scoped, delete. No provider transfer is implemented yet.
- Memory console UI now has pause/auto-learn/retention/apply + visual memories.

**Phase 2 — Character Studio: SHIPPED.**
- Local persona store (max 20), built-in Ultron/Zora protected, custom create/delete/select.
- Custom persona adds a fixed behaviour instruction to the system prompt; no new permissions.
- Reachable from the "Character" control and Settings → Character.

**Phase 3 — Skills Library: SHIPPED.**
- `/api/skills/catalog` built from the live registry (83 capabilities, real risk levels).
- Cards describe only; "Use in chat" puts a request in the message box. Nothing runs from the page.

**Phase 4 — Settings Hub + provider keys: SHIPPED.**
- Tabs: General, Provider, Character, Memory, Privacy, About.
- Provider keys are written to the local `.env` (0600), never returned by the API, restart required.
- Key entry is only meaningful with the backend reachable; a wrong/empty key is rejected.

**Phase 5 — Secure transport + XFCE companion: PARTIAL.**
- Optional bearer-token protection (`security.require_auth`, default **false** = current trusted-single-user loopback).
- When on: REST + all WebSockets fail closed (401/close 4401), origin check, launcher prints the token once, dashboard pairing screen, companion sends the token.
- **Not done:** real XFCE tray/hotkey validation, threat-model sign-off, same-user-malware protection (out of scope for a bearer token), and default-on hardening. Do not call this a completed security audit.

**Tests:** backend 1452 passed / 1 skipped / 263 subtests; frontend 199 passed / 36 files; six mocked browser sizes pass. New tests: `tests/test_phases_1_5.py` (14) and `frontend/src/components/PhaseHubs.test.jsx` (5).
**Honest limits:** no live provider key was configured, so memory auto-learn, provider reachability and real AI replies were not exercised end-to-end. No real Arch/XFCE device test.

## G. Implementation status — 15 December 2026 (Phase 6-10 shipped in sandbox)

**Phase 6 — Visual Hub designer: SHIPPED (local, no provider needed).**
- Board source now parses `# Section`, `? Decision`, `start`/`end` and plain process steps (max 24 lines).
- Vertical flow and Grid layout toggle; node kind colours; `SECTION ·` / `DECISION` labels; step count excludes section bands.
- Download SVG **and** Download PNG (canvas 2x); both export the same bounded layout. Plain sequential diagram kept for compatibility.
- Live UI check: board toolbar (vertical/grid, SVG, PNG) verified at 1440x900.

**Phase 7 — Your World web picks + Awareness: SHIPPED (opt-in).**
- `/api/settings/your_world` GET/POST: `web_picks`, `awareness` (StrictBool, both default **false**).
- `/api/your_world/refresh` does real web search (`tools/_realsearch.py`) **only** for bounded local interests (task/event titles, no raw messages) and only when `web_picks` is on. No internet = no picks, never invented.
- `/api/awareness` returns a local time/task-count note; off by default; **no screen, window, camera or audio capture**.
- Your World panel has a Web picks on/off toggle + "Search the open web"; the toggle was verified live (off -> on).

**Phase 8 — Remote pairing + peer voice: PARTIAL (chat relay + experimental walkie-talkie call).**
- `/api/remote/session` issues a 6-char code + secret token (TTL 600s, max 3); `/api/remote/verify`; `/api/remote/chat` relays text to the local orchestrator.
- Settings → Remote tab: create code, verify this device. Verified live (code shown, wrong token -> 401).
- New experimental voice call: `POST /ws/call?code=&token=` (max 2 peers) relays MediaRecorder Opus/WebM chunks (250 ms); `backend/app/core/call_relay.py` only relays — it never stores or decodes audio. UI in Settings → Remote (`RemoteCall.jsx`). `tests/test_desktop_extras.py` covers join/relay/leave/close codes.
- **Live check (13 Dec):** do WS peers ne asli relay verify kiya — A→B chunk pahuncha, peer_left JSON gaya, teesra peer 4403, galat token/code 4401/4402. Bug mila aur fix hua: endpoint ne pehle `accept()` kiya (warna ASGI 500), aur `peer_left` ab valid JSON hai (pehle Python repr bana raha tha).
- **Not done:** phone/mobile app, end-to-end encryption, QR pairing, push notifications, real-device microphone test. Do not call this a phone call or a secure call.

**Phase 9 — Performance/offline: SHIPPED (local tripwires).**
- `scripts/check_bundle_budget.py`: main JS 366,241 B (< 500 KiB), assets 551,407 B (< 1.5 MiB) — PASS.
- `docs/PERFORMANCE.md`: lazy panels, lazy tool registry, offline behaviour, budgets, sampler command.
- Offline banner in the shell (browser connectivity only); local features keep working.

**Phase 10 — Release/QA: SHIPPED as checklists (device part pending).**
- `docs/RELEASE_CHECKLIST.md` and `docs/ARCH_XFCE_QA_MATRIX.md` (14 rows) — must be filled by hand on the real Arch + XFCE PC.
- CLI: `python -m backend.app.cli companion` launches the experimental mini (optional `ULTRON_LOCAL_TOKEN` / `--token`).

**Tests now:** backend **1473 passed / 1 skipped / 263 subtests**; frontend **201 passed / 36 files**; six-size mocked browser run PASS; `tests/test_phases_6_10.py` (9), `phase6_10_ui_check.py` (live UI) and `tests/test_desktop_extras.py` (9) PASS. Prebuilt 31 files, digest `5a7c2e776b404592763e1eaccb5b33419caf43f53ad1580822dfd49ee9db8660`.
**Honest limits:** no live provider key, no real Arch/XFCE device, no real microphone/tray/hotkey, no remote peer. Remote pairing, web picks and awareness are opt-in and were tested only against the local backend. Do not claim "tested on Arch/XFCE" or "secure remote call".

## H. Install readiness — 15 December 2026 (ready to install today)

**One command:** `bash scripts/install_arch.sh` (dry-run first). Runbook: `docs/INSTALL_TODAY.md`.

**Verified end-to-end in the sandbox (production path, not the dev server):**
- `install_arch.sh` real run: venv → deps → `cli setup` → `npm ci` + build → prebuilt regen → budget check → `cli start --check` → `desktop.doctor` — all OK.
- Launcher (`cli start`, `ULTRON_NO_BROWSER=1`): prebuilt verified, backend `CONNECTED 127.0.0.1:8000`, frontend `CONNECTED 127.0.0.1:5173`, `ULTRON IS ONLINE`, startup **6.9 s**, AI Core `LOCAL ONLY (providers not configured)`.
- Production dashboard smoke (Playwright): title `ULTRON V2`, orb + panel + board toolbar present, **no console/page errors**.

**Bug found and fixed while doing this (would have broken a Node-less install):**
- `scripts/ship_ui.sh` and the new installer wrote `build-meta.json` `files` as a **list** of names, but `launcher._prepare_from_prebuilt` expects `{relative_path: sha256}`. Result: `'list' object has no attribute 'items'` and a silent fallback to an npm build. Both writers now emit the checksum map; `frontend/prebuilt` regenerated (31 files, digest `d69343df…`).
- New regression tests: `tests/test_prebuilt_manifest.py` (4) — manifest is a checksum map, checksums match, digest matches source, and the launcher accepts the shipped manifest on a fresh layout.

**Still honest:** the sandbox has no display/mic/tray/hotkey and no live provider key, so audio, microphone, tray, global shortcut, notifications and real AI replies are **not** verified. `docs/ARCH_XFCE_QA_MATRIX.md` must be filled on the PC. Do not claim "tested on Arch/XFCE" before that.

## I. Final task audit — 15 December 2026 (har gap ka sach)

**One-command re-verify:** `bash scripts/final_verify.sh` → prints a per-gate summary and a final PASS line (backend 1473 passed / 1 skipped / 263 subtests; frontend 201 passed / 36 files; build + prebuilt digest `5a7c2e77…` + budget + manifest contract + installer dry-run + assets).

| # | Gap / task | Plan | Status | Evidence / honest note |
|---|---|---|---|---|
| G1 | Memory pause, auto-learn, retention | P1 | **DONE** | `/api/settings/memory`; orchestrator gate; retention prune; `test_phases_1_5.py` |
| G2a | Visual memories (local photo+caption) | P1 | **DONE** | `memory/visual_memories.py`, UI; provider transfer only on request |
| G2b | Face lock | P2 (optional) | **PARTIAL — code done, camera test pending** | `backend/app/security/face_lock.py` (OpenCV contrib LBPH), `GET/POST /api/face-lock/*` + Settings → Privacy UI. Honest: convenient unlocking, not a security control. Camera needed, sandbox me verify nahi hua |
| G3 | Custom character | P2 | **DONE** | persona store, protected Ultron/Zora, UI |
| G4 | Skills library UI | P3 | **DONE** | `/api/skills/catalog` (83), cards; nothing runs without approval |
| G5 | Settings hub | P4 | **DONE** | General/Provider/Character/Memory/Remote/Privacy/About |
| G6 | Push-to-talk / tray / mini | P5 | **PARTIAL — code done, PC test pending** | `pushtotalk listen` global hotkey (`ULTRON_HOTKEY`, default `<ctrl>+<alt>+space`) + `desktop/tray_app.py` system tray + launcher auto-start (`ULTRON_TRAY=0` off). Needs a display/mic — sandbox me chal nahi sakta |
| G7 | Visual designer | P6 | **DONE** | sections/decisions, vertical+grid, SVG+PNG export |
| G8 | Your World web picks | P7 | **DONE (opt-in)** | real search from bounded local interests only; off by default |
| G9 | Awareness | P7 | **DONE (opt-in)** | local time/task note only; no screen/window/audio capture |
| G10 | Remote / mobile | P8 | **PARTIAL** | chat relay + pairing code + experimental `/ws/call` voice walkie-talkie (max 2 peers, server only relays); **no mobile app, no E2EE, no QR/push, no device mic test** |
| G11 | Authenticated transport | P5 | **DONE (optional)** | bearer token, REST 401 / WS 4401, origin check, PairGate; default **off** |
| G12 | Arch/XFCE real validation | P8/P10 | **DEVICE-ONLY** | `docs/ARCH_XFCE_QA_MATRIX.md` (14 rows) — fill on the PC |
| P0 | Real provider key | Prereq | **USER** | installer creates `.env` template; key never overwritten |
| P9 | Performance / offline | P9 | **DONE (local tripwires)** | budget PASS, `docs/PERFORMANCE.md`, offline banner |
| P10 | Release / QA | P10 | **DONE (checklists)** | `docs/RELEASE_CHECKLIST.md`, `docs/INSTALL_TODAY.md` |

### Sirf PC par hi ho sakta hai (sandbox claim nahi kar sakta)
1. Microphone + speaker + browser speech (real audio path).
2. System tray, global hotkey, XFCE pin, notifications.
3. Multi-monitor / DPI scaling on the real laptop + monitor.
4. Real provider key → asli AI reply, memory auto-learn end-to-end.
5. Remote pairing with a second device.
6. Face lock (code ho gaya; camera enrol/verify PC par baaki).
7. Tray + global hotkey on a real XFCE session.
8. Peer voice call with two real microphones (Opus chunks relay).

### Note
- Doc me absolute claim (jaise sab-tests-pass wala literal) likhna ek test (`test_repair_phase10_release.py`) ko fail karta hai — doc me paraphrase rakho; script ka final status line waisa hi rahega.

### Cleanup / freshness
- `frontend/dist` ↔ `frontend/prebuilt` sync verified (31 files, no missing/extra/mismatch).
- No scratch/temp files in the repo; no TODO/FIXME in the new modules.
- `scripts/final_verify.sh` ek command me sab gates chalata hai.
- `data/` me sandbox runtime artifacts hain (memory DB + token). Installer `.env`/`data` overwrite nahi karta; chaaho to install se pehle `data/` backup/clean kar lo.


## L. GitHub + browser reality — 13 December 2026

**Repo:** https://github.com/dubessix/Ultron_v_03 (public). Poora project push ho gaya (7 commits, 174 files). Purana `dubessix/draft-pln` ab bhi hai; naya home `Ultron_v_03` hai.

**Push kechte ka sach:** local clone shallow tha, isliye pehli push reject hui (missing parent object); `git fetch --unshallow` se poora history liya. CI workflow file ke liye OAuth token me `workflow` scope chahiye tha — device login se add kiya.

**Browser support (as of Dec 2026):**
- Typing, tools, memory, settings, visual designer, remote — **har modern browser** me chalta hai (Firefox, Brave, Chrome, Edge, Safari).
- Microphone **listening** ke liye Web Speech recognition chahiye: Chrome/Edge (vendor cloud, internet), Safari, **desktop Firefox 160+** (on-device, ~40 languages), **Brave 1.100+** (on-device English, staged rollout). Firefox for Android abhi nahi.
- Spoken replies Edge TTS se aate hain (server-side) — har browser me play hote hain.
- README aur `useVoice.js` ke error messages isi hisaab se update kiye gaye hain; purani "Brave/Opera/Firefox have no working speech" wording hatai gayi.

**G2b face lock / G6 tray-hotkey / G10 voice** — code + local checks done, asli PC test baaki (QA matrix 18 rows).


## N. Arch PC par install fix — Python 3.14 / numpy wheel (13 December 2026)

**Problem (aapke terminal se):** `pip install` ne numpy 2.2.6 **source se build** kiya (cp314 wheel nahi hai), aur compiler ne `attribute 'target' argument 'evex512' is unknown` diya.

**Cause:** Arch ka default `python3` ab **3.14** hai; `numpy==2.2.6` ke cp314 wheels nahi hain.

**Fix:** `requirements.txt` + `constraints.txt` me marker-based pin:
- `numpy==2.2.6 ; python_version < "3.14"` (purana tested path)
- `numpy==2.4.3 ; python_version >= "3.14"` (cp314 wheel — PyPI se confirm)

Baaki binary deps cp314-compatible paye gaye: opencv-contrib (cp37-abi3), pillow 13, pydantic-core 2.46.4, psutil 7.2.2, PyYAML 6.0.3, websockets 17 — sab ke cp314 wheels hain. Sirf numpy problem tha.

**Verify:** sandbox me numpy 2.4.3 install karke poora suite chalaya (green), phir 2.2.6 restore. Naya test `tests/test_python_requirements.py` marker lines lock karta hai; `test_v2_step_e_upkeep` ab multiple marker-pins handle karta hai. README + INSTALL_TODAY me troubleshooting row add hui.

**User ke liye recovery:** `git pull && rm -rf .venv && bash scripts/install_arch.sh`.
