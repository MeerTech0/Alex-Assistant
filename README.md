# Alex AI 1.0.0

A production-packaged, voice-enabled personal desktop assistant for **Windows 10/11 x64**, plus its premium Vercel download website.

- **Official website:** https://alex-pc.vercel.app
- **Windows installer:** https://github.com/MeerTech0/Alex-Assistant/releases/latest/download/AlexAI-Setup.exe
- **Release notes and checksums:** https://github.com/MeerTech0/Alex-Assistant/releases/tag/v1.0.0

## What the original project does

The uploaded project is a CustomTkinter desktop app with five concerns:

1. **GUI (`gui.py`)** — orange/cyan Jarvis-style HUD, chat log, CPU/RAM/uptime and a running-window switcher.
2. **AI (`grok_client.py`)** — despite the legacy filename, it calls **Groq's OpenAI-compatible API** with `openai/gpt-oss-120b` and keeps conversational context.
3. **Local intents (`intent.py`)** — deterministic commands are handled locally instead of spending an AI request.
4. **Windows actions (`pc_control.py`, `open_apps.py`)** — launch apps/websites/paths, set master volume, lock/restart/shutdown, enumerate/focus windows.
5. **Voice (`voice.py`)** — microphone transcription via Google Speech Recognition and local Windows speech output via SAPI/pyttsx3.

## Problems found in the attachments and fixed here

- **Critical credential leak:** `config.py` contained a live-looking Groq key. It has **not** been copied into this project. Revoke that key in Groq Console immediately.
- **Startup crash:** GUI imported `open_apps`, but the attached file was named `app.py`. The package now contains `alex/open_apps.py`; root `app.py` remains a compatibility shim.
- **Missing dependencies:** `pywin32` and `psutil` were used but absent from `requirements.txt`. All Windows dependencies are now pinned.
- **Tkinter thread violations:** network and voice threads updated widgets directly. All UI mutations now pass through a queue polled on the main thread.
- **Import-time failures:** the OpenAI client and TTS engine were initialized at import time, so a missing key/audio device could prevent startup. Both are now lazy and gracefully handled.
- **Unsafe power actions:** shutdown/restart previously fired in five seconds without confirmation. They now require explicit confirmation and use a 30-second cancellable window.
- **Unbounded context/raw errors:** chat history is bounded and provider failures become safe, actionable messages without leaking headers or credentials.
- **Windows app launching:** common Chrome/VS Code install paths, URI apps and registered App Paths are supported without `shell=True`.

## User experience

- First launch opens Settings. Each user supplies their **own Groq API key** (`BYOK`). The key is tested against Groq, then encrypted using **Windows DPAPI**.
- AI requests go directly from the user's PC to Groq. There is no Alex backend and no shared developer key.
- Typed local commands work without a key. Microphone transcription and AI chat require internet; TTS uses Windows SAPI.
- Per-user data lives in `%LOCALAPPDATA%\AlexAI`:
  - `credentials.bin` — DPAPI-encrypted key (never inside `settings.json`)
  - `settings.json` — model and voice preferences
  - `logs\alex.log` — rotating technical log with key-shaped values redacted

## Commands

| Command | Result |
| --- | --- |
| `open chrome`, `open notepad`, `open vscode` | Launch an app |
| `open youtube`, `open github.com` | Open a known site or valid HTTP(S) URL |
| `open C:\Users\Me\Documents` | Open a file/folder |
| `volume 35` | Set master volume to 35% |
| `lock pc` | Lock Windows |
| `shutdown pc` / `restart pc` | Confirm, then schedule in 30 seconds |
| `cancel shutdown` | Abort pending shutdown/restart |
| `clear chat` / `new chat` | Reset context and activity log |
| `time`, `date`, `help` | Local information / command guide |

Anything else is sent to Groq for natural chat in Roman Urdu or English.

## Run from source (Windows)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Set `GROQ_API_KEY` for development if you do not want to save a key, or paste a key in Settings. Never commit `.env` files or credentials.

## Build and verify the Windows installer on Windows

Prerequisites: Python 3.12 x64 and Inno Setup 6.7.4.

```powershell
.\packaging\build_windows.ps1
```

The script:

1. Creates an isolated environment and installs pinned dependencies.
2. Runs unit tests and source runtime checks.
3. Builds `dist\AlexAI\AlexAI.exe` with PyInstaller onedir.
4. Compiles `release\AlexAI-Setup.exe` with branded Inno Setup wizard artwork.
5. Silently installs to a temporary per-user directory.
6. Runs the installed frozen runtime and GUI smoke tests.
7. Checks product version and generates SHA-256 + `release-manifest.json`.
8. Silently uninstalls and verifies removal.

Useful non-destructive checks:

```powershell
python main.py --smoke-test --smoke-report report.json
python main.py --network-smoke-test --smoke-report network.json  # invalid probe key; expects Groq 401
.\dist\AlexAI\AlexAI.exe --diagnostics --smoke-report diagnostics.json
.\dist\AlexAI\AlexAI.exe --gui-smoke-test --smoke-report gui.json
```

## Automated GitHub Release

`.github/workflows/windows-installer.yml` runs on `windows-latest` for `workflow_dispatch` and version tags such as `v1.0.0`. It verifies the pinned Inno Setup installer by SHA-256, builds and tests everything, uploads artifacts, and creates a GitHub Release from `CHANGELOG.md`.

Optional Authenticode signing is supported with repository secrets:

- `WINDOWS_CERTIFICATE_BASE64`
- `WINDOWS_CERTIFICATE_PASSWORD`

Without a public code-signing certificate, Windows SmartScreen can show **Unknown publisher**. This is disclosed honestly on the website; users should only download from the official site and verify SHA-256.

Stable public download:

```
https://github.com/MeerTech0/Alex-Assistant/releases/latest/download/AlexAI-Setup.exe
```

## Website (`website/`)

Vanilla HTML/CSS/JS built with Vite; no trackers, external font requests or runtime CDN dependencies. The visual system is a custom coded adaptation of the free [Undertone Framer template](https://www.framer.com/marketplace/templates/undertone/) by Jitu Raut, with original Alex AI content, illustrations and interactions—not a Framer runtime or hosted embed.

Pages: Home (`/`), Features (`/features`), Security (`/security`), Download (`/download`), Privacy (`/privacy`), Terms (`/terms`) and a custom `404.html`. Shared navigation/footer, sound-field canvases, command demos, use-case tabs, comparison slider and credential-flow tabs live in `app.js`. Hanken Grotesk, Instrument Serif and JetBrains Mono are self-hosted with their OFL licenses under `public/fonts/`.

```bash
cd website
npm ci
npm run dev
npm run build
```

`website/public/release.json` controls the download URL, file size and SHA-256 displayed on the site. `vercel.json` adds clean URLs, immutable asset caching and strict CSP/security headers. `robots.txt`, `sitemap.xml` and a matching 1200×630 social card are included for production SEO/sharing.

The primary production origin is `https://alex-pc.vercel.app`. The former `alex-command.vercel.app` hostname permanently redirects to the matching short-URL path so website links embedded in released v1.0.0 installers continue to work.

## Security note for the project owner

**Rotate the key that was present in the uploaded `config.py` before distributing anything.** Removing it from new code does not invalidate a key that has already been shared. Never post a replacement key in chat, GitHub issues, screenshots or source control.
