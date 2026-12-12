"""Application settings and secure, per-user credential storage.

No API key is shipped with Alex. On Windows, a user's Groq key is protected
with Windows DPAPI, so only the same Windows user can decrypt it.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import re
import sys
import tempfile
from dataclasses import asdict, dataclass
from logging.handlers import RotatingFileHandler

from . import __version__

APP_NAME = "Alex AI"
ASSISTANT_NAME = "Alex"
APP_VERSION = __version__
APP_PUBLISHER = "Alex AI"
APP_WEBSITE = "https://alex-ai-assistant.vercel.app"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"
GROQ_KEYS_URL = "https://console.groq.com/keys"
SUPPORTED_LANGUAGES = {
    "ur-PK": "Urdu (Pakistan)",
    "en-PK": "English (Pakistan)",
    "en-US": "English (US)",
    "hi-IN": "Hindi (India)",
}

_LOGGER = logging.getLogger(__name__)
_KEY_PATTERN = re.compile(r"^gsk_[A-Za-z0-9_-]{16,}$")
_SECRET_LOG_PATTERN = re.compile(r"gsk_[A-Za-z0-9_-]+")


@dataclass(frozen=True)
class AppSettings:
    model: str = DEFAULT_MODEL
    voice_replies: bool = True
    voice_language: str = "ur-PK"
    speech_rate: int = 175


def data_dir() -> Path:
    """Return the writable per-user data directory without creating it."""
    override = os.environ.get("ALEX_DATA_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        root = os.environ.get("LOCALAPPDATA")
        base = Path(root) if root else Path.home() / "AppData" / "Local"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "AlexAI"


def settings_path() -> Path:
    return data_dir() / "settings.json"


def credentials_path() -> Path:
    return data_dir() / "credentials.bin"


def log_path() -> Path:
    return data_dir() / "logs" / "alex.log"


def resource_path(relative: str) -> Path:
    """Resolve a bundled resource in source and PyInstaller builds."""
    bundle_root = getattr(sys, "_MEIPASS", None)
    root = Path(bundle_root) if bundle_root else Path(__file__).resolve().parent
    return root / relative


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".alex-", delete=False) as handle:
            temp_name = handle.name
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if os.name != "nt":
            os.chmod(temp_name, 0o600)
        os.replace(temp_name, path)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def load_settings() -> AppSettings:
    defaults = AppSettings()
    try:
        raw = json.loads(settings_path().read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return defaults
        model = raw.get("model", defaults.model)
        language = raw.get("voice_language", defaults.voice_language)
        rate = raw.get("speech_rate", defaults.speech_rate)
        if not isinstance(model, str) or not model.strip() or len(model) > 120:
            model = defaults.model
        if language not in SUPPORTED_LANGUAGES:
            language = defaults.voice_language
        if not isinstance(rate, int) or isinstance(rate, bool):
            rate = defaults.speech_rate
        return AppSettings(
            model=model.strip(),
            voice_replies=bool(raw.get("voice_replies", defaults.voice_replies)),
            voice_language=language,
            speech_rate=max(100, min(260, rate)),
        )
    except FileNotFoundError:
        return defaults
    except (OSError, ValueError, TypeError) as exc:
        _LOGGER.warning("Could not read settings; defaults restored: %s", exc)
        return defaults


def save_settings(settings: AppSettings) -> None:
    model = settings.model.strip()
    if not model or len(model) > 120 or any(ch in model for ch in "\r\n"):
        raise ValueError("Model name sahi nahi hai.")
    if settings.voice_language not in SUPPORTED_LANGUAGES:
        raise ValueError("Voice language supported nahi hai.")
    clean = AppSettings(
        model=model,
        voice_replies=bool(settings.voice_replies),
        voice_language=settings.voice_language,
        speech_rate=max(100, min(260, int(settings.speech_rate))),
    )
    payload = json.dumps(asdict(clean), indent=2, ensure_ascii=False).encode("utf-8")
    _atomic_write(settings_path(), payload)


def validate_api_key(api_key: str) -> str:
    clean = api_key.strip()
    if not _KEY_PATTERN.fullmatch(clean):
        raise ValueError("Sahi Groq API key daalein (key 'gsk_' se shuru hoti hai).")
    return clean


def environment_api_key() -> str:
    """Return an explicitly configured environment key, if present."""
    return (os.environ.get("GROQ_API_KEY") or os.environ.get("GROK_API_KEY") or "").strip()


def save_api_key(api_key: str) -> None:
    clean = validate_api_key(api_key)
    if os.name == "nt":
        import win32crypt

        encrypted = win32crypt.CryptProtectData(
            clean.encode("utf-8"), "Alex AI Groq credential", None, None, None, 0
        )
        _atomic_write(credentials_path(), encrypted)
    else:
        # Development fallback only. Distributed Windows builds always use DPAPI.
        _atomic_write(credentials_path(), b"ALEX-DEV-CREDENTIAL\n" + clean.encode("utf-8"))


def get_api_key() -> str:
    env_key = environment_api_key()
    if env_key:
        return env_key
    path = credentials_path()
    try:
        payload = path.read_bytes()
        if os.name == "nt":
            import win32crypt

            _, decoded = win32crypt.CryptUnprotectData(payload, None, None, None, 0)
            return decoded.decode("utf-8").strip()
        prefix = b"ALEX-DEV-CREDENTIAL\n"
        if payload.startswith(prefix):
            return payload[len(prefix):].decode("utf-8").strip()
    except FileNotFoundError:
        pass
    except (OSError, ValueError, UnicodeError) as exc:
        _LOGGER.warning("Saved credential could not be read: %s", exc)
    except Exception as exc:  # pywintypes.error is platform-specific
        _LOGGER.warning("Windows credential decryption failed: %s", exc)
    return ""


def has_api_key() -> bool:
    return bool(get_api_key())


def credential_source() -> str | None:
    if environment_api_key():
        return "environment"
    if not credentials_path().exists():
        return None
    return "windows-dpapi" if os.name == "nt" else "development-file"


def clear_api_key() -> None:
    try:
        credentials_path().unlink()
    except FileNotFoundError:
        pass


class _SecretRedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
            record.msg = _SECRET_LOG_PATTERN.sub("gsk_…[redacted]", message)
            record.args = ()
        except Exception:
            pass
        return True


def configure_logging() -> Path:
    destination = log_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    if any(getattr(handler, "_alex_handler", False) for handler in root.handlers):
        return destination
    handler = RotatingFileHandler(
        destination, maxBytes=1_000_000, backupCount=2, encoding="utf-8"
    )
    handler._alex_handler = True  # type: ignore[attr-defined]
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    handler.addFilter(_SecretRedactingFilter())
    root.addHandler(handler)
    if os.environ.get("ALEX_DEBUG") == "1":
        console = logging.StreamHandler()
        console.addFilter(_SecretRedactingFilter())
        root.addHandler(console)
    return destination
