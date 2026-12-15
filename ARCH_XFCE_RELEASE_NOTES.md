# Arch + XFCE compatibility update

Target: Arch Linux + XFCE. This is an incremental compatibility update, not a claim that every planned feature is supported or finished. `docs/ARCH_XFCE_GUIDE.md` contains setup, diagnostics, safety limitations and an on-device checklist.

## What changed

- `start_ultron.sh` detects Arch/Arch-derived distributions when `.venv` is absent and stops with an Arch guide instead of launching the Ubuntu/apt installer. No packages are installed automatically.
- Added a read-only, no-network diagnostic: `.venv/bin/python -m desktop.doctor`. It reports environment and binary presence, not actual functional/audio/security results.
- Added `start_mini.sh` for the existing experimental Tk mini. It checks the Python environment and Tk, supports the existing port options, and neither starts nor stops the backend. The mini still uses an unauthenticated local HTTP API. Only use on a trusted local machine.
- Restored an explicit wake/command-capture phase indicator gated by reported listening state; removed an outdated exact UI dependency assertion by updating it to include both reduced-motion inputs. This does not prove microphone or browser operation.
- Added Arch detection, diagnostics and mini-window smoke tests. The mini smoke uses a fake backend and virtual X11 display, not XFCE or real hardware.

## Validation

- Full Python suite using `TZ=Asia/Kolkata`: **1303 passed, 1 skipped, 263 subtests passed**. The skipped test requires a display; separately under Xvfb the graphical mini smoke passed with a fake client. Test fixtures isolate production data. This is not an audit and does not validate live providers, devices or native XFCE window management.
- Frontend **174 passed / 31 files**, production build passed; default-loopback prebuilt bundle rebuilt with matching source digest.
- Selected Arch/XFCE adapters, safe-coding tests and prototype tests: **67 passed, 12 subtests**, including the virtual-display mini smoke.
- Targeted Ruff and shell syntax checks passed. No actual Arch or XFCE environment was available here; the host was Debian and the GUI test used Xvfb without an XFCE window manager.

## Still pending

Real Arch/XFCE manual QA including voice, system audio, providers, pin/window-manager behavior, scale and monitor handling; Phase 5 shared project selection, mission workflow/board and end-to-end exit gates; Phase 6 authenticated IPC, lifecycle, voice/approval UI, tray/global hotkey and on-device security QA. Phase 7 screen/vision behavior was not changed. Full notes are in `PHASE_5_6_NOTES.md`; prior phase notes still apply. No GitHub push.
