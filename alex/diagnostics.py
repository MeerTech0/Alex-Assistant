"""Non-destructive package diagnostics used by Windows CI and users."""
from __future__ import annotations

import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
from typing import Any

from . import __version__, config, intent, pc_control


def _write_report(path: Path | None, report: dict[str, Any]) -> None:
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def run_smoke_test(report_path: Path | None = None) -> bool:
    checks: dict[str, bool] = {}
    details: dict[str, Any] = {}
    previous_data_dir = os.environ.get("ALEX_DATA_DIR")
    try:
        with tempfile.TemporaryDirectory(prefix="alex-smoke-") as temp_dir:
            os.environ["ALEX_DATA_DIR"] = temp_dir
            fake_key = "gsk_" + ("SmokeTest1234" * 3)
            config.save_api_key(fake_key)
            checks["credential_roundtrip"] = config.get_api_key() == fake_key
            checks["credential_permissions_or_dpapi"] = (
                config.credential_source() == "windows-dpapi" if os.name == "nt" else True
            )
            config.clear_api_key()
            checks["credential_removal"] = not config.has_api_key()

            settings = config.AppSettings(model=config.DEFAULT_MODEL, voice_replies=False, voice_language="en-PK")
            config.save_settings(settings)
            loaded = config.load_settings()
            checks["settings_roundtrip"] = loaded == settings
            checks["key_not_in_settings"] = fake_key not in config.settings_path().read_text(encoding="utf-8")

            checks["intent_app_before_website"] = intent.detect_command("open notepad").kind == "app"
            checks["intent_website"] = intent.detect_command("open youtube").kind == "website"
            checks["intent_volume"] = intent.detect_command("volume 42").kind == "volume"
            shutdown = intent.detect_command("shutdown pc")
            checks["destructive_confirmation"] = bool(shutdown.confirmation) and shutdown.executor is not None
            checks["unsafe_url_rejected"] = pc_control.normalize_website("javascript:alert(1)") is None

            modules = [
                "customtkinter", "openai", "speech_recognition", "pyaudio",
                "pyttsx3", "psutil", "comtypes", "pycaw.pycaw",
            ]
            if os.name == "nt":
                modules.extend(["win32gui", "win32crypt", "pythoncom"])
            for module_name in modules:
                importlib.import_module(module_name)
            checks["runtime_imports"] = True
            if os.name == "nt" and not os.environ.get("WINEPREFIX"):
                import pyttsx3

                engine = pyttsx3.init(driverName="sapi5")
                engine.stop()
                checks["native_sapi_engine"] = engine is not None

            if getattr(sys, "frozen", False):
                checks["bundled_icon"] = config.resource_path("assets/alex.ico").is_file()
                checks["bundled_customtkinter_theme"] = any(
                    Path(config.resource_path("customtkinter")).glob("assets/themes/*.json")
                )

            package_versions = {}
            for package in ("customtkinter", "openai", "SpeechRecognition", "PyAudio", "pyttsx3", "pycaw", "pywin32"):
                try:
                    package_versions[package] = importlib.metadata.version(package)
                except importlib.metadata.PackageNotFoundError:
                    pass
            details["packages"] = package_versions
    except Exception as exc:
        checks["unexpected_error"] = False
        details["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if previous_data_dir is None:
            os.environ.pop("ALEX_DATA_DIR", None)
        else:
            os.environ["ALEX_DATA_DIR"] = previous_data_dir

    report = {
        "ok": bool(checks) and all(checks.values()),
        "version": __version__,
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "frozen": bool(getattr(sys, "frozen", False)),
        "checks": checks,
        "details": details,
    }
    _write_report(report_path, report)
    return report["ok"]


def run_network_smoke_test(report_path: Path | None = None) -> bool:
    """Exercise frozen TLS/HTTP code with an intentionally invalid key."""
    from .grok_client import AIClientError, test_connection

    report: dict[str, Any] = {"mode": "network-smoke", "ok": False}
    try:
        test_connection("gsk_AlexInvalidPackagingProbe1234567890", config.DEFAULT_MODEL)
        report["error"] = "Invalid probe unexpectedly authenticated"
    except AIClientError as exc:
        report["ok"] = exc.code == "authentication"
        report["result"] = exc.code
    except Exception as exc:
        report["error"] = type(exc).__name__
    _write_report(report_path, report)
    return bool(report["ok"])


def collect_diagnostics() -> dict[str, Any]:
    return {
        "app": config.APP_NAME,
        "version": __version__,
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "frozen": bool(getattr(sys, "frozen", False)),
        "api_key_configured": config.has_api_key(),
        "credential_storage": config.credential_source(),
        "model": config.load_settings().model,
        "data_directory": str(config.data_dir()),
        "log_file": str(config.log_path()),
    }
