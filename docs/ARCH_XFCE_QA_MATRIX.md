# Arch Linux + XFCE — device QA matrix

**This is a checklist, not a test result.** The sandbox has no display, no microphone and no XFCE session, so every row must be filled in by hand on the real machine. Do not mark a row passed from the sandbox.

## Before you start
- Arch + XFCE session, `xfce4-panel` running, `pipewire`/`pulseaudio` available.
- Backend and dashboard started with `start_ultron.sh` (or the launcher).
- One provider key configured (Settings → Provider) if you want real AI replies.

## Matrix

| # | Area | Command / action | Pass condition | Result |
|---|---|---|---|---|
| 1 | Launch | `start_ultron.sh` | Backend + dashboard reach CONNECTED, browser opens | |
| 2 | Diagnostics | `python -m backend.app.cli doctor` | No unexpected FAIL; audio/binding reported honestly | |
| 3 | Display scaling | Open on laptop (1366×768) and monitor (1920×1080) | No overlap of orb, controls, cards, board | |
| 4 | Multi-monitor | Move window to the second monitor | Layout stays usable, no clipped panels | |
| 5 | Panel/tray | `python -m backend.app.cli companion` | Mini window opens, pin works, text chat works | |
| 6 | Push-to-talk binding | `python -m backend.app.cli pushtotalk bind` then press Ctrl+Super+Space | Ultron opens ready to listen; `pushtotalk status` shows the binding | |
| 7 | Microphone | Grant mic, speak a command | Recognition text appears; wrong/no mic is reported, not silent | |
| 8 | Audio output | Ask for a spoken reply | Voice plays through the default sink; no crackle/drop | |
| 9 | Idle resources | `python -m backend.app.cli sampler --pid <pid> --seconds 30` | RSS/CPU reported; note the number, compare after changes | |
| 10 | Autostart | Log out / log in | Ultron starts if enabled; does not start if disabled | |
| 11 | Network offline | Disable Wi-Fi, reload | Offline banner shows; local features still work; AI says it is unavailable | |
| 12 | Crash/restart | Kill the backend, restart | Dashboard reports the outage; no stale "working" state forever | |
| 13 | Local token | Set `security.require_auth: true`, restart | Pairing screen appears; wrong token is rejected | |
| 14 | Remote pairing | Settings → Remote → create code, verify | Code works within its TTL; expired code is rejected | |

## Known sandbox limits
- No real XFCE, audio, tray, hotkey or hardware was exercised here.
- Browser speech may use the browser's own service.
- A local bearer token does not protect against malicious code running as the same OS user.
