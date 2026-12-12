"""Explicit, user-requested Windows PC actions. No shell command evaluation."""
from __future__ import annotations

import logging
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import webbrowser
from urllib.parse import urlparse

IS_WINDOWS = os.name == "nt"
_LOGGER = logging.getLogger(__name__)

APPS = {
    "notepad": "notepad.exe",
    "calculator": "calculator:",
    "paint": "mspaint.exe",
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "file explorer": "explorer.exe",
    "explorer": "explorer.exe",
    "task manager": "taskmgr.exe",
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "edge": "msedge.exe",
    "word": "winword.exe",
    "excel": "excel.exe",
    "vscode": "Code.exe",
    "vs code": "Code.exe",
    "settings": "ms-settings:",
}

APP_ALIASES = {
    "you tube": "youtube",
    "whats app": "whatsapp",
    "vs-code": "vscode",
    "visual studio code": "vscode",
}

WEBSITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "facebook": "https://www.facebook.com",
    "github": "https://github.com",
    "groq": "https://console.groq.com",
}

_DOMAIN_RE = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}(?::\d{2,5})?(?:[/?#].*)?$",
    re.IGNORECASE,
)
_SINGLE_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$", re.IGNORECASE)


def _windows_only() -> str:
    return "PC control sirf Windows 10/11 par available hai."


def _candidate_paths(name: str, executable: str) -> list[Path]:
    env = os.environ
    candidates: list[Path] = []
    if name in {"chrome", "google chrome"}:
        for root in (env.get("PROGRAMFILES"), env.get("PROGRAMFILES(X86)"), env.get("LOCALAPPDATA")):
            if root:
                candidates.append(Path(root) / "Google" / "Chrome" / "Application" / "chrome.exe")
    if name in {"vscode", "vs code"}:
        for root in (env.get("LOCALAPPDATA"), env.get("PROGRAMFILES")):
            if root:
                candidates.append(Path(root) / "Programs" / "Microsoft VS Code" / "Code.exe")
                candidates.append(Path(root) / "Microsoft VS Code" / "Code.exe")
    return candidates


def open_app(name: str) -> str:
    clean = APP_ALIASES.get(name.lower().strip(), name.lower().strip())
    executable = APPS.get(clean)
    if not executable:
        known = ", ".join(sorted({"notepad", "calculator", "chrome", "edge", "explorer", "vscode"}))
        return f"'{name}' meri app list mein nahi hai. Examples: {known}."
    if not IS_WINDOWS:
        return _windows_only()
    try:
        if executable.endswith(":"):
            os.startfile(executable)  # type: ignore[attr-defined]
        else:
            launched = False
            for candidate in _candidate_paths(clean, executable):
                if candidate.is_file():
                    subprocess.Popen([str(candidate)], close_fds=True)
                    launched = True
                    break
            if not launched:
                resolved = shutil.which(executable) or shutil.which(executable.removesuffix(".exe"))
                if resolved:
                    subprocess.Popen([resolved], close_fds=True)
                else:
                    # ShellExecute respects registered Windows App Paths (Office, etc.).
                    os.startfile(executable)  # type: ignore[attr-defined]
        return f"{clean} khol diya."
    except OSError as exc:
        _LOGGER.info("Could not launch %s: %s", clean, exc)
        return f"{clean} open nahi ho saka. Check karein ke app installed hai."


def normalize_website(value: str) -> str | None:
    target = value.strip().strip('"')
    known = APP_ALIASES.get(target.lower(), target.lower())
    if known in WEBSITES:
        return WEBSITES[known]
    if target.lower().startswith(("http://", "https://")):
        parsed = urlparse(target)
        if parsed.scheme in {"http", "https"} and parsed.hostname and " " not in parsed.netloc:
            return target
        return None
    if "://" in target or any(ch.isspace() for ch in target):
        return None
    if _DOMAIN_RE.fullmatch(target):
        return "https://" + target
    return None


def open_website(name: str) -> str:
    url = normalize_website(name)
    if not url:
        return "Website naam/URL sahi nahi hai. Example: open youtube ya open https://example.com"
    if not IS_WINDOWS:
        return _windows_only()
    try:
        webbrowser.open(url, new=2)
        return f"{name.strip()} browser mein khol diya."
    except webbrowser.Error:
        return "Default browser open nahi ho saka."


def open_file_or_folder(path: str) -> str:
    clean = os.path.expandvars(os.path.expanduser(path.strip().strip('"')))
    target = Path(clean)
    if not target.exists():
        return f"Yeh path nahi mila: {clean}"
    if not IS_WINDOWS:
        return _windows_only()
    try:
        os.startfile(str(target))  # type: ignore[attr-defined]
        return f"Khol diya: {target.name or clean}"
    except OSError:
        return "File/folder open nahi ho saka. Windows association ya permission check karein."


def set_volume(level: int) -> str:
    if not IS_WINDOWS:
        return _windows_only()
    clamped = max(0, min(int(level), 100))
    try:
        import comtypes
        from pycaw.pycaw import AudioUtilities

        comtypes.CoInitialize()
        try:
            device = AudioUtilities.GetSpeakers()
            if device is None:
                return "Koi active speaker/audio output nahi mila."
            device.volume_percent = clamped
        finally:
            comtypes.CoUninitialize()
        return f"Volume {clamped}% set kar diya."
    except Exception as exc:
        _LOGGER.info("Volume change failed: %s", exc)
        return "Volume set nahi ho saka. Active audio output aur Windows sound service check karein."


def _run_windows_command(arguments: list[str]) -> subprocess.CompletedProcess[str]:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return subprocess.run(
        arguments,
        capture_output=True,
        text=True,
        timeout=10,
        creationflags=flags,
        check=False,
    )


def shutdown_pc(delay_seconds: int = 30) -> str:
    if not IS_WINDOWS:
        return _windows_only()
    delay = max(5, min(int(delay_seconds), 120))
    result = _run_windows_command([
        "shutdown.exe", "/s", "/t", str(delay), "/c", "Alex AI: confirmed shutdown request"
    ])
    if result.returncode != 0:
        return "Windows shutdown command accept nahi hua. Dobara koshish karein."
    return f"PC {delay} seconds mein shutdown hoga. Cancel karne ke liye likhein: cancel shutdown"


def restart_pc(delay_seconds: int = 30) -> str:
    if not IS_WINDOWS:
        return _windows_only()
    delay = max(5, min(int(delay_seconds), 120))
    result = _run_windows_command([
        "shutdown.exe", "/r", "/t", str(delay), "/c", "Alex AI: confirmed restart request"
    ])
    if result.returncode != 0:
        return "Windows restart command accept nahi hua. Dobara koshish karein."
    return f"PC {delay} seconds mein restart hoga. Cancel karne ke liye likhein: cancel shutdown"


def cancel_shutdown() -> str:
    if not IS_WINDOWS:
        return _windows_only()
    result = _run_windows_command(["shutdown.exe", "/a"])
    if result.returncode == 0:
        return "Pending shutdown/restart cancel kar diya."
    return "Koi pending shutdown/restart nahi mila."


def lock_pc() -> str:
    if not IS_WINDOWS:
        return _windows_only()
    import ctypes

    if ctypes.windll.user32.LockWorkStation():
        return "PC lock kar diya."
    return "Windows PC lock nahi kar saka."
