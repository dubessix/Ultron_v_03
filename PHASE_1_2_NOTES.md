# Phase 1 & 2 — Ultron and Zora

## What changed

- Settings → **Ultron reply language**: Auto (default), English, Hindi or Hinglish. The preference is saved in the existing local SQLite metadata and applies to Ultron's model prompt. Explicit current-message language requests are supported by the instruction, but actual model behavior can vary. Offline deterministic responses and fixed tool/status messages are not translated.
- Settings → **Microphone recognition language**: chooses the existing browser STT setting; it does not automatically detect multiple languages or enable the microphone. A change may take effect at the next recognition restart. Browser/provider support varies.
- Zora's personality prompt and automatic handoff behavior were not changed. The existing personality selector remains in the main controls.
- Log → **Tool activity** shows session-matched, bounded, non-sensitive tool-call states produced by the native agent loop. It reports only what the tool returned; success does not mean an external background job finished. Calls outside this loop and the first turn before the UI knows its session may not appear. An open `running` state can become stale after a connection loss; use the chat and existing logs to verify.
- The existing approval card displays more fields already supplied by the backend and the offered expiry. It continues to use the existing backend token and does not change authorization policies or claim comprehensive security coverage.

## How to use

Start the app using the repository's normal launcher. Open the **Settings** shortcut in the central workspace. Choose the Ultron reply language separately from microphone recognition. Select the existing Ultron/Zora button to switch personality. Open the **Log** tab to view supported tool-call events; when an action requires approval use the existing Approve/Cancel card.

## Limits and safety

- This is an initial integration, not completion of every planned Phase 1 and 2 feature. An Auto/Manual personality policy control, full timeline coverage across all execution paths, reconnect reconciliation, and a comprehensive security audit are not implemented.
- Current Edge TTS voice configuration is unchanged. Hindi pronunciation, actual model output, microphones and speakers need real-device testing on the owner's Windows and Linux machines, with working provider credentials. Speech recognition uses one selected language at a time.
- No user data was intentionally modified; tests use the repository's isolated test storage. No code was pushed to GitHub.
