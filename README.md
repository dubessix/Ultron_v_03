# Ultron v03 — Personal Desktop Assistant (Ultron + Zora)

Created by **Debjeet (`dubessix`)** as a long-term local-first engineering, study, planning and personal AI partner.

Ultron is a **Jarvis-style assistant that runs on your own PC**. You talk or type; the assistant decides by itself which tool to use — open apps, find folders, read/write files, run shell commands, Git, reminders, tasks, calendar, weather, research, music, memory — and answers you in a British Jarvis voice. **Zora** is the second, calmer personality who takes over automatically when you sound stressed.

> **Honest status (read this first).** Status: **Personal V1 release candidate** — not a finished product. Automated tests pass in the development sandbox (backend **1473 passed / 1 skipped / 263 subtests**, frontend **201 passed / 36 files**). The sandbox has **no display, microphone, camera or real AI key**, so audio, tray, global hotkey, face lock and live AI replies are **not** claimed as tested. Final acceptance on the owner's real hardware (browser, microphone, speakers, Spotify) and live AI keys is still required — this is the **owner-laptop acceptance** step. See [section 15](#15-honest-limits--what-is-not-claimed) before trusting any claim.

---

## Contents

1. [What it does](#1-what-it-does)
2. [What you need](#2-what-you-need)
3. [Install — Arch Linux + XFCE (recommended)](#3-install--arch-linux--xfce-recommended)
4. [Install — manual](#4-install--manual)
5. [Add your API keys](#5-add-your-api-keys)
6. [Start and stop](#6-start-and-stop)
7. [First-run checklist on the PC](#7-first-run-checklist-on-the-pc)
8. [Features](#8-features)
9. [Voice — listening and speaking](#9-voice--listening-and-speaking)
10. [Push-to-talk, tray and mini window](#10-push-to-talk-tray-and-mini-window)
11. [Remote pairing and peer voice](#11-remote-pairing-and-peer-voice)
12. [Settings reference](#12-settings-reference)
13. [Update to the newest code](#13-update-to-the-newest-code)
14. [Run the tests](#14-run-the-tests)
15. [Honest limits — what is NOT claimed](#15-honest-limits--what-is-not-claimed)
16. [Troubleshooting](#16-troubleshooting)
17. [Project layout and docs](#17-project-layout-and-docs)

---

## 1. What it does

- **Chat that uses tools** — the model gets native tool schemas and runs an inspect → act → observe loop (bounded). Keyword rules are only hints; the model decides.
- **Real approvals** — risky actions (delete, overwrite, shell changes, sending file contents to a cloud AI) pause for a one-time, action-bound Approve token.
- **Memory** — local SQLite memory with full-text + vector search, pause / auto-learn / retention controls, visual memories (photo + caption), and an honest provenance label.
- **Characters** — built-in Ultron and Zora (protected), plus custom personas. Personalities change wording, not permissions.
- **Skills library** — reviewed capability cards from the live tool registry; nothing runs without approval.
- **Visual Hub designer** — sections, decisions, vertical/grid layout, SVG + PNG export.
- **Your World** — opt-in daily picks from bounded local interests (real web search, never invented).
- **Awareness** — opt-in, off by default; local time/task note only, no screen/window/audio capture.
- **Settings hub** — one place for provider keys, voice, memory, remote, privacy and about.
- **Optional local token** — bearer-token protection for the loopback API/WebSocket (off by default).
- **Experimental extras** — face lock (local LBPH), system tray + global hotkey, and a 2-peer peer voice relay.

---

## 2. What you need

| Need | Why |
|---|---|
| **Arch Linux + XFCE** (primary target) | The reviewed install path and device QA matrix target this setup |
| **Python 3.10+** | Runs the backend |
| **Git** | Clone and updates |
| A browser with **Web Speech recognition** — Chrome, Edge, Safari, desktop **Firefox 160+**, or **Brave 1.100+** (on-device English) | Only the microphone listening needs this; typing, tools, memory and settings work in any modern browser |
| Internet | Cloud AI brain + Edge TTS voice |
| At least one **Groq** / **Gemini** / **NVIDIA** key | Without a key the assistant says it is offline instead of pretending |
| Node.js 20.19+ | *Only* if you change frontend code or ports — normal install uses the bundled prebuilt UI |
| 8 GB RAM | Recommended |

Optional XFCE helpers (only if you want those features):

```bash
sudo pacman -S --needed thunar xfce4-terminal xfce4-settings-manager xfce4-screenshooter xflock4 libnotify
```

---

## 3. Install — Arch Linux + XFCE (recommended)

The installer was exercised end-to-end in the development sandbox (venv → deps → setup → prebuilt UI → launcher → healthy backend + dashboard in about 7 seconds). The real PC still has to prove audio, microphone, tray and hotkey.

### Step 1 — copy the project to the PC

```bash
# however you normally copy it (USB, git clone, rsync). Example:
#   rsync -a /path/to/Ultron_v_03/ ~/ultron/
cd ~/ultron
```

### Step 2 — look at what the installer will do

```bash
bash scripts/install_arch.sh --dry-run
```

### Step 3 — really install

```bash
bash scripts/install_arch.sh
```

The installer:

- checks Arch + Python + git (node/npm optional),
- creates `.venv` and installs `requirements.txt` with `constraints.txt`,
- runs `cli setup` (creates `.env` template **only if absent** — your keys are never overwritten),
- builds the UI **or** uses the bundled `frontend/prebuilt` (no Node needed),
- verifies assets and prints the next steps.

Optional flags: `--xfce-deps` (installs the XFCE helper packages with pacman), `--reinstall-venv`, `--allow-non-arch`.

---

## 4. Install — manual

```bash
git clone https://github.com/dubessix/Ultron_v_03.git
cd Ultron_v_03
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -c constraints.txt
python -m backend.app.cli setup
python -m backend.app.cli doctor
```

`setup` never overwrites an existing `.env` or `config.yaml`.

---

## 5. Add your API keys

Copy `.env.example` to `.env` (setup does this for you) and paste real keys. **Never commit `.env` or paste keys in chat/issues.**

| Key | Get it at | Used for |
|---|---|---|
| `GROQ_API_KEY_1` … `GROQ_API_KEY_4` | https://console.groq.com | Main brain (fast, tool calling) |
| `GEMINI_API_KEY_1` … `GEMINI_API_KEY_4` | https://aistudio.google.com | Backup brain + memory search |
| `NVIDIA_API_KEY_1` … `NVIDIA_API_KEY_4` | https://build.nvidia.com | Coding brain |
| `TAVILY_API_KEY` | https://tavily.com | Web research (optional) |
| `GITHUB_USERNAME_n` + `GITHUB_TOKEN_n` | GitHub → Settings → Developer settings → Tokens | GitHub tools (optional) |

- Any slot may be filled; empty values and placeholders are ignored. Slots may be non-contiguous.
- **One Groq key is enough to start.**
- Models are configurable in `config.yaml` (env overrides: `GROQ_CHAT_MODEL`, `GEMINI_CHAT_MODEL`, `NVIDIA_CHAT_MODEL`, `GEMINI_EMBEDDING_MODEL`).

| Purpose | Default |
|---|---|
| Groq chat | `openai/gpt-oss-120b` |
| Gemini chat | `gemini-2.5-flash` |
| NVIDIA coding | `nvidia/nemotron-3-ultra-550b-a55b` |
| Gemini embedding | `gemini-embedding-001` |

---

## 6. Start and stop

```bash
./start_ultron.sh
```

You should see `ULTRON IS ONLINE`, `Dashboard http://127.0.0.1:5173`, and a browser tab should open. Keep that terminal open (it is the service console).

- App: **http://127.0.0.1:5173** (or `http://localhost:5173`)
- Backend health: http://127.0.0.1:8000/api/health

**Stop:** `.venv/bin/python -m backend.app.cli stop`

**Health check:** `.venv/bin/python -m backend.app.cli doctor`

**Autostart:** `.venv/bin/python -m backend.app.cli autostart on` (user service on Linux, no sudo).

Once per day, on the first start, Ultron greets you with a short briefing.

---

## 7. First-run checklist on the PC

Do these by hand — they are the only real proof:

- [ ] Dashboard loads, orb centred, no overlap at laptop and monitor resolution.
- [ ] Microphone: click the mic and speak; text appears.
- [ ] Voice: ask for a spoken reply; audio plays.
- [ ] Memory: Settings → Memory, toggle pause/auto-learn, open the memory browser.
- [ ] Visual Hub: Board → describe → Create → Vertical/Grid → Download PNG.
- [ ] Your World: turn **Web picks** on, then **Search the open web** (needs internet).
- [ ] Settings → Privacy: face lock enrol/check/disable (needs camera).
- [ ] Push-to-talk binding and status (section 10).
- [ ] Settings → Remote: create a pairing code, verify (optional).
- [ ] Fill `docs/ARCH_XFCE_QA_MATRIX.md` (18 rows).

---

## 8. Features

| Area | What you get | Honest note |
|---|---|---|
| **Memory** | Pause, auto-learn, retention days, delete-all with exact confirmation, provenance label | Automatic learning is skipped when paused/off; explicit remember still works |
| **Visual memories** | Local photo + caption, bounded size/types, delete | Photos go to a provider only if you ask |
| **Face lock** | Settings → Privacy: enrol/check/disable, local OpenCV LBPH model | **Convenient unlocking, not a security control.** Camera test pending on a real PC |
| **Characters** | Ultron/Zora protected, custom personas (max 20) | Personas change wording, not permissions |
| **Skills** | Reviewed capability cards from the live registry (83) | Nothing runs from the page without approval |
| **Settings hub** | General / Provider / **Model** / Character / Memory / Remote / Privacy / About | Keys written to local `.env` (0600), never returned by the API |
| **Visual designer** | Sections, decisions, vertical + grid, SVG + PNG export | Works locally, no provider needed |
| **Your World** | Opt-in web picks from bounded local interests | Off by default; no internet = no picks, never invented |
| **Awareness** | Local time/task note | Off by default; **no** screen/window/camera/audio capture |
| **Auth** | Optional bearer token: REST 401, WS 4401, origin check, PairGate | Default **off**; loopback/CORS is not authentication |
| **Remote** | Pairing code + token (TTL 600 s), chat relay | Not a phone, not a mobile app, not end-to-end encrypted |
| **Peer voice** | 2-peer Opus/WebM relay over `/ws/call` | Server only relays; **not** end-to-end encrypted; not a phone network |
| **Tray / hotkey** | `cli tray`, `cli pushtotalk listen`, launcher auto-start | Needs a display; sandbox could not exercise it |
| **Performance** | Bundle budget tripwires, lazy panels, offline banner | Budget check passes locally |

---

## 9. Voice — listening and speaking

**Listening** uses the browser's own speech recognition (Web Speech API), so the PC stays light.

| Browser | Microphone listening | Note |
|---|---|---|
| **Chrome / Edge** | Works | Audio goes to the vendor's speech service — needs internet |
| **Safari** | Works | Vendor service |
| **Desktop Firefox 160+** | Works | On-device recognition (about 40 languages); no internet needed for the transcript |
| **Brave 1.100+** | Works (English) | On-device recognition, rolled out in stages — you may not have it yet |
| Other Chromium forks / Electron | Varies | The API may exist but the recognition service may fail; the app shows an honest message |
| Firefox for Android | Not supported | Use a desktop browser |

Other rules:

| Rule | Why |
|---|---|
| Open **`http://localhost:5173`** or **`http://127.0.0.1:5173`** | Browsers allow the mic only on localhost/https |
| Internet on | The AI brain and the spoken replies need it; Chrome/Edge recognition also needs it |
| Allow the microphone | Lock icon → Microphone → Allow → reload |

Everything else — typing, tools, memory, settings, visual designer, remote — works in **any** modern browser, including Firefox and Brave.

Say the wake word and the command together: **"Hey Ultron, open the calendar."** Wake words: `hey ultron`, `ultron`, `wake up ultron`, `ultron wake up`, `wake up`. **Say the wake word before every command** — speech without "Ultron" is ignored. **Click the Mic button again to stop listening.** The mic pauses while Ultron speaks.

**Speaking** uses Microsoft Edge neural voices (free, needs internet) via `POST /api/speak`. The whole reply is synthesized as **one continuous MP3 stream** (single request, streamed to the browser), so there is no silence between sentences. A progress watchdog releases the mic only if playback actually stalls for 12 s — it never cuts a reply that is still moving.

**He also talks while he works.** Every tool step (a web search, reading a file, running a command, opening an app…) is announced out loud as it starts — "Processing a web search", "Processing a file read request" — instead of staying silent until the answer. These lines are deliberately **generic**: they never say your search words, file paths or commands. If an answer arrives while an announcement is still playing, the answer waits for it rather than cutting it mid-word. (A browser-only preference `ultron.progressVoice.v1` in `localStorage` can turn these work announcements off or limit them to quiet hours; the activity line in the UI always shows them.)

| Personality | Voice |
|---|---|
| Ultron | `en-GB-RyanNeural`, rate -4 %, pitch -2 Hz |
| Zora | `en-IN-NeerjaExpressiveNeural`, rate -2 %, pitch +1 Hz |

Change these in `config.yaml` → `voice`.

---

## 10. Push-to-talk, tray and mini window

```bash
# XFCE shortcut (Ctrl+Super+Space) that opens Ultron ready to listen
.venv/bin/python -m backend.app.cli pushtotalk bind
.venv/bin/python -m backend.app.cli pushtotalk status
.venv/bin/python -m backend.app.cli pushtotalk unbind

# Global hotkey listener for this session (default <ctrl>+<alt>+space)
.venv/bin/python -m backend.app.cli pushtotalk listen
# override: ULTRON_HOTKEY='<ctrl>+<alt>+u' .venv/bin/python -m backend.app.cli pushtotalk listen

# Optional system tray icon (auto-started by the launcher; ULTRON_TRAY=0 disables)
.venv/bin/python -m backend.app.cli tray

# Experimental mini window (text only, no approvals granted there)
.venv/bin/python -m backend.app.cli companion
```

All of these are **opt-in** and need a real desktop session. They were never exercised in the sandbox.

---

## 11. Remote pairing and peer voice

**Chat relay (partial):**

1. Settings → Remote → **Create pairing code** (6-char code + secret token, TTL 600 s).
2. On the other browser, verify with the code + token.
3. The paired browser can use the remote chat relay.

**Peer voice (experimental):** Settings → Remote → **Start call**. Two paired browsers relay Opus/WebM audio chunks over `/ws/call` (max 2 peers). The server only relays — it never stores or decodes audio. **Not end-to-end encrypted, not a phone network.**

**Not done:** mobile app, QR pairing, push notifications, real-device microphone test.

---

## 12. Settings reference

| File | What's in it |
|---|---|
| `.env` | Your private API keys (never share) |
| `config.yaml` | Models, voice, ports, security, wake words, backups |
| `frontend/.env` | Optional: `VITE_API_URL`, `VITE_VOICE_LANG` |
| `data/` | Your database, memory, logs, backups (stays on your PC) |

**Settings → Model** shows the effective model for every provider (Groq, Gemini, NVIDIA and the
memory embedding model), the candidate order Ultron tries, the embedding dimensions and any config
validation problem. It is a truthful read-only view (`GET /api/models`) — switching the active model
is a `config.yaml` / environment change plus a backend restart, not a hot-switch.

Useful environment variables: `GROQ_CHAT_MODEL`, `GEMINI_CHAT_MODEL`, `NVIDIA_CHAT_MODEL`, `ULTRON_ACCESS_MODE`, `ULTRON_TERMINAL_POLICY`, `ULTRON_HOME`, `ULTRON_TRAY`, `ULTRON_HOTKEY`.

Optional local token (recommended on a shared machine):

```bash
# config.yaml -> security.require_auth: true, then restart; paste the printed token once
```

---

## 13. Update to the newest code

```bash
cd Ultron_v_03
git pull
python -m pip install -r requirements.txt -c constraints.txt
```

Then start Ultron again. The prebuilt frontend in `frontend/prebuilt/` is updated with each change, so Node is not needed. If you change frontend code yourself, the launcher rebuilds it (needs Node 20.19+).

---

## 14. Run the tests

```bash
python -m pip install -r requirements-dev.txt
TZ=Asia/Kolkata python -m pytest -q
cd frontend && npm ci && npx vitest run && npm run build
```

Expected in the development sandbox: **backend 1473 passed / 1 skipped / 263 subtests**, **frontend 201 passed / 36 files**. `scripts/final_verify.sh` runs every sandbox-verifiable gate and prints one summary.

The tests use a fake AI brain and a fake microphone. They check logic, not your real keys, mic, speakers, camera or tray.

---

## 15. Honest limits — what is NOT claimed

- **Not** "tested on Arch/XFCE" — only the install path was exercised in a sandbox; `docs/ARCH_XFCE_QA_MATRIX.md` must be filled on the real PC.
- **Not** a security audit. The optional local token is not a defence against malicious code running as the same OS user.
- **Not** end-to-end encrypted remote/voice. The relay passes audio between two peers; it does not store or decode it.
- **Not** a phone/mobile product. No mobile app, QR, push or carrier integration.
- **Not** real AI replies without a configured provider key. Without a key the assistant says so.
- **Not** face-lock security. LBPH is convenient unlocking, not a control.
- **Not** verified audio/microphone/tray/hotkey/camera in the sandbox — those need your PC.
- **Not** a claim that deleting a memory proves removal from chat history, exports or backups.

---

## 16. Troubleshooting

| Problem | Fix |
|---|---|
| Replies say offline | No working AI key — add one in `.env`, run **Ultron Doctor** |
| `ULTRON START FAILED` | read `data/logs/launcher-ui.log`, then `.venv/bin/python -m backend.app.cli doctor` |
| Port already in use | another Ultron is running: `.venv/bin/python -m backend.app.cli stop` |
| No browser opened | open `http://127.0.0.1:5173` manually |
| `.venv` broken | `bash scripts/install_arch.sh --reinstall-venv` |
| pip tries to **build numpy from source** (`attribute 'target' argument 'evex512' is unknown`) | Arch's Python 3.14 has no `numpy==2.2.6` wheel. The requirements select `numpy==2.4.3` on Python 3.14. Update (`git pull`), then `rm -rf .venv && bash scripts/install_arch.sh` |
| UI looks stale | `bash scripts/ship_ui.sh` (or re-run the installer) |
| Voice listening does nothing | Use Chrome/Edge at localhost, allow the mic, check the heard text |
| No sound | Internet needed for Edge TTS; check speakers; click once on the page (autoplay block) |
| Voice still stops between sentences | Update (`git pull`) — replies are now one continuous stream, not one request per sentence |
| Ultron is silent while searching/working | Update (`git pull`) — every tool step is now announced out loud as it starts |
| Voice call says "connection failed" | Update (`git pull`) — the call now targets the backend WebSocket; the static page server has no WS proxy. Calls are desktop-browser only (loopback + HTTPS mic rules) |
| Action waits forever | look for the **Approve** button in the top bar |

---

## 17. Project layout and docs

| Path | What it is |
|---|---|
| `backend/app/` | FastAPI backend, tools, memory, orchestrator, security |
| `frontend/` | React UI + bundled `prebuilt/` production build |
| `desktop/` | Tray, hotkey listener, companion mini, doctor |
| `scripts/` | `install_arch.sh`, `ship_ui.sh`, `final_verify.sh`, budget check |
| `docs/` | `INSTALL_TODAY.md`, `ARCH_XFCE_GUIDE.md`, `ARCH_XFCE_QA_MATRIX.md`, `RELEASE_CHECKLIST.md`, `PERFORMANCE.md` |
| `tests/` | Backend regression tests |
| `STONIC_GAP_PHASED_PLAN.md` | Gap-by-gap plan and honest status audit |

Built by **Debjeet (`dubessix`)**. Ultron and Zora are original characters; the Jarvis/FRIDAY inspiration is an interaction style, not copied assets or claimed powers.
