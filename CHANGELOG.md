# Alex AI 1.0.0

First production Windows release.

### Highlights
- Voice + text AI chat in Roman Urdu and English through your own Groq API key.
- Local commands for apps, websites, files/folders, volume, window switching and power actions.
- First-run Groq setup with live key/model verification.
- Windows DPAPI credential encryption; no API key bundled in the installer or written to settings JSON.
- Confirmation and a 30-second cancellation window for shutdown/restart.
- Thread-safe CustomTkinter HUD, live system stats and running-app switcher.

### Reliability and packaging fixes
- Fixed the original `open_apps` / `app.py` filename mismatch.
- Added missing `pywin32` and `psutil` dependencies and pinned reproducible Windows packages.
- Marshalled all worker-thread UI updates onto Tk's main thread.
- Added graceful microphone, TTS, network and API error handling.
- Built a per-user x64 PyInstaller onedir app and branded Inno Setup installer with Start Menu shortcut, optional desktop shortcut/autostart, upgrade cleanup and uninstall.

### Verification
The release pipeline runs unit tests, source and frozen runtime smoke tests, a GUI startup/shutdown smoke test, silent installation, an installed-app smoke test, version/checksum checks and silent uninstallation.

### Notes
- Windows 10/11 x64. No administrator rights required for the default per-user install.
- Bring your own Groq API key for AI chat. Typed local commands work without one.
- Microphone transcription needs internet; spoken replies use Windows SAPI.
- This binary is unsigned unless an Authenticode certificate is configured in the release workflow. Windows SmartScreen may show **Unknown publisher**; verify the SHA-256 published with this release.
