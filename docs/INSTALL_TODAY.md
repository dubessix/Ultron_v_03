# Install today — Arch Linux + XFCE (step by step)

**Status: the install path was exercised end-to-end in the sandbox on 15 Dec 2026** (venv → deps → setup → prebuilt UI → launcher → healthy backend + dashboard in ~7 s). The real PC still has to prove audio, microphone, tray and hotkey.

## 0. Before you start (5 min)
- Back up any existing Ultron folder, `.env` and `data/` first.
- Use a normal user account inside a graphical XFCE session (not `sudo`, not SSH).
- Have your provider key(s) ready (Groq / Gemini / NVIDIA). One real key is enough.

## 1. Copy the project to the PC
```bash
# however you normally copy it (USB, git clone, rsync). Example:
#   rsync -a /path/to/draft-pln/ ~/ultron/
cd ~/ultron
```

## 2. Install (one command)
```bash
# First look at what it will do:
bash scripts/install_arch.sh --dry-run

# Then really install:
bash scripts/install_arch.sh
```
The installer:
- checks Arch + Python + git (node/npm optional),
- creates `.venv` and installs `requirements.txt` with `constraints.txt`,
- runs `cli setup` (creates `.env` template **only if absent** — your keys are never overwritten),
- builds the UI **or** uses the bundled prebuilt (no Node needed),
- verifies assets and prints the next steps.

Optional flags: `--xfce-deps` (installs the XFCE helper packages with pacman), `--reinstall-venv`, `--allow-non-arch`.

Optional XFCE helpers (only if you want those features):
```bash
sudo pacman -S --needed thunar xfce4-terminal xfce4-settings-manager xfce4-screenshooter xflock4 libnotify
```

## 3. Add your provider key
```bash
nano .env      # put a real key in GROQ_API_KEY_1 / GEMINI_API_KEY_1 / NVIDIA_API_KEY_1
chmod 600 .env
```

## 4. Start
```bash
./start_ultron.sh
```
You should see `ULTRON IS ONLINE`, `Dashboard http://127.0.0.1:5173`, and a browser tab should open. Keep that terminal open (it is the service console).

## 5. First-run checks (do these on the PC)
- Dashboard loads, orb centred, no overlap at your laptop and monitor resolution.
- Microphone: click the mic and speak; text should appear.
- Voice: ask for a spoken reply; audio should play.
- Memory: Settings → Memory, toggle pause/auto-learn, open the memory browser.
- Visual Hub: Board → describe → Create → try Vertical/Grid → Download PNG.
- Your World: turn **Web picks** on, then **Search the open web** (needs internet).
- Settings → Remote: create a pairing code, verify (optional).
- Push-to-talk (asks permission, never automatic):
  ```bash
  .venv/bin/python -m backend.app.cli pushtotalk bind
  .venv/bin/python -m backend.app.cli pushtotalk status
  ```
- Optional local token (recommended if the machine is shared):
  ```bash
  # config.yaml -> security.require_auth: true, then restart; paste the printed token once
  ```

## 6. Fill the honest checklist
`docs/ARCH_XFCE_QA_MATRIX.md` — 18 rows, fill by hand. `docs/RELEASE_CHECKLIST.md` for data/rollback.

## Troubleshooting
| Symptom | What to do |
|---|---|
| `ULTRON START FAILED` | read `data/logs/launcher-ui.log`, then `.venv/bin/python -m backend.app.cli doctor` |
| Port already in use | another Ultron is running: `.venv/bin/python -m backend.app.cli stop` |
| No browser opened | open `http://127.0.0.1:5173` manually |
| `.venv` broken | `bash scripts/install_arch.sh --reinstall-venv` |
| pip tries to **build numpy from source** (`attribute 'target' argument 'evex512' is unknown`) | Arch's Python 3.14 has no numpy 2.2.6 wheel. `requirements.txt` now selects `numpy==2.4.3` on Python 3.14 (wheel). Update (`git pull`) and reinstall: `rm -rf .venv && bash scripts/install_arch.sh` |
| UI looks stale | `bash scripts/ship_ui.sh` (or re-run the installer) |

## Honest limits (do not skip)
The installer checks files and commands, **not** microphone, speakers, tray, hotkey, notifications or provider reachability. Those need the real PC. No claim of "tested on Arch/XFCE" until `docs/ARCH_XFCE_QA_MATRIX.md` is filled.
