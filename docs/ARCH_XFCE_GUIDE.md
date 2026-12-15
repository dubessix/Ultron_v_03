# Ultron on Arch Linux + XFCE — target guide

Arch + XFCE is the primary compatibility target for this branch. **This is not a claim that every feature is complete or has passed real Arch/XFCE QA.** Development checks so far used mocks and a virtual X11 display without XFCE; real machine testing is still needed. XFCE can run in different sessions; X11 and Wayland capabilities may differ.

## Before upgrading an existing installation

Back up your existing Ultron directory, config, `.env`, data, memory and backups before copying an update. Do not overwrite your existing `.env` or data with an archive's files. Never post API keys or private data in issue reports. No installation below is run automatically by the code changes.

## First setup (fresh source checkout)

Use a regular user account inside a graphical XFCE session. Review commands first. The following use Arch's package manager; they require internet and sudo authorization. Package versions and rolling-release compatibility must be verified on your machine:

```bash
sudo pacman -S --needed python python-pip tk git
cd /path/to/draft-pln
```

**One-command installer (preferred, reviewed and idempotent):**
```bash
bash scripts/install_arch.sh --dry-run   # see what it will do
bash scripts/install_arch.sh             # venv + deps + setup + UI + verify
```
It creates `.venv`, installs `requirements.txt` with `constraints.txt`, runs `cli setup` (never overwrites an existing `.env`), builds the UI or uses the bundled prebuilt, then verifies assets. `--xfce-deps` also installs the optional XFCE helper packages. Full copy-paste runbook: `docs/INSTALL_TODAY.md`.

Manual equivalent (if you prefer each step):
```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints.txt
.venv/bin/python -m backend.app.cli setup
./start_ultron.sh
```

`setup` creates missing local runtime files and an `.env` template if absent; it is designed not to overwrite an existing `.env`. Configure your own provider keys securely as described in `SETUP_GUIDE.md`. No key/provider connectivity is verified by a successful install. If your Arch Python version is too new for a pinned dependency, the install may fail; use a compatible Python environment and report the error rather than loosening pins blindly.

Git is needed for Git features. The bundled verified prebuilt frontend is intended for default local ports; building from source or a changed backend URL may require compatible Node/npm (`sudo pacman -S --needed nodejs npm`; check launcher's minimum version). XFCE integration tools such as `thunar`, `xfce4-terminal`, `xfce4-settings-manager`, `xfce4-screenshooter`, `xflock4` and `notify-send` are optional for their respective existing features, not a guarantee they will work on every session. Install only what you need from your configured repositories.

`start_ultron.sh` now detects Arch/Arch-derived distributions when `.venv` is missing and stops with this guide instead of launching Ubuntu's apt-based setup. It leaves existing Ubuntu behavior intact. If a partial `.venv` already exists, repair it manually; its mere presence does not prove installation succeeded.

## Read-only local diagnostics

```bash
.venv/bin/python -m desktop.doctor
# Existing, broader diagnostic (may probe local services):
.venv/bin/python -m backend.app.cli doctor
```

The first command prints desktop/session indicators, presence of GUI tools, Tk and bundled frontend files. It does not install packages, start services, contact providers or check microphone/speaker operation. An environment variable or executable being present does not prove permissions or actual functionality. Review output before sharing: it describes your local environment.

## Mini companion (experimental)

Start the full Ultron backend first using its normal launcher, then in another terminal:

```bash
./start_mini.sh
# Custom ports only if configured on your machine:
./start_mini.sh --api-port 8000 --ui-port 5173
```

The mini uses a **separate chat session**, text input, a desktop-manager-dependent pin request, and an open-dashboard button. It does not start the backend. The mini is not a floating click-through orb, tray app or voice client. For voice and approval actions use the full browser dashboard. The window does not itself grant approval tokens and attempts to cancel confirmations it receives; cancellation may fail and earlier steps may already have run. Closing the mini does not cancel in-flight work.

**Security:** the current mini talks to the existing unauthenticated loopback HTTP API. Loopback and health checks do not authenticate the server or protect against malicious local processes/users. Use only a trusted single-user machine and a trusted running backend. Chat requests may invoke existing tools, change files or contact providers under current policies. Authenticated IPC, audit, lifecycle/reconnect and real device QA remain open items.

## Voice and desktop capabilities

Use the existing dashboard in a supported Chrome/Edge browser and manually enable the microphone. Browser, desktop audio routing (PipeWire/PulseAudio), microphone permissions, speech services, selected locale and network/provider access must be tested on the actual system. No microphone, speech output, tray, notifications, XFCE pin, focus, multi-monitor/DPI or global shortcut functionality was proven by the virtual-display smoke test.

The work-in-progress registry flow requires separate approval for capture and analysis, binds image bytes to a SHA-256 fingerprint, and rechecks them before transfer; mocked denial and file-swap tests pass. This is not a security audit: direct internal invocation can bypass the registry, and there is no built-in visual preview. Analysis sends the image to Gemini and captures stay on disk. Do not use vision on sensitive data until review is complete. See `P3_P8_DEVELOPMENT_STATUS.md`.

## Suggested on-device checks

1. Run read-only doctor, inspect output, start the backend and verify the dashboard loads.
2. Test typed chat and voice with non-sensitive content; verify the currently selected personality and language.
3. In an isolated temporary Git repository, verify Code → Git status and routine preview. Routine loading may create the default routines file; preview does not authorize execution and labels can contain sensitive text.
4. Try the experimental mini, switch personality, test pin/unpin and open-dashboard; quit the mini and confirm your backend remains running. Do not test destructive operations.
5. Check keyboard focus, scaling, audio, configured ports and error recovery. Record exact errors and versions, but redact private content and credentials.

Phase 5's full mission board/shared project selector and Phase 6's authenticated transport and real Arch/XFCE acceptance remain unfinished. See `PHASE_5_6_NOTES.md`.
