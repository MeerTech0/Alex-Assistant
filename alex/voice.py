"""Voice input (Google Speech Recognition) and offline Windows speech output."""
from __future__ import annotations

import logging
import os
import threading

from . import config

_LOGGER = logging.getLogger(__name__)
_SPEECH_LOCK = threading.Lock()


class VoiceError(RuntimeError):
    pass


def speak(text: str) -> None:
    clean = " ".join(text.split()).strip()
    if not clean:
        return
    if os.name != "nt":
        _LOGGER.info("Speech output skipped: Windows SAPI is unavailable")
        return
    with _SPEECH_LOCK:
        pythoncom = None
        engine = None
        try:
            import pythoncom
            import pyttsx3

            pythoncom.CoInitialize()
            engine = pyttsx3.init(driverName="sapi5")
            engine.setProperty("rate", config.load_settings().speech_rate)
            engine.say(clean)
            engine.runAndWait()
        except Exception as exc:
            _LOGGER.info("Text-to-speech unavailable: %s", exc)
            raise VoiceError("Voice reply play nahi ho saki; text response available hai.") from exc
        finally:
            if engine is not None:
                try:
                    engine.stop()
                except Exception:
                    pass
            if pythoncom is not None:
                pythoncom.CoUninitialize()


def listen() -> str:
    """Listen once and return recognized text, or raise a safe VoiceError."""
    try:
        import speech_recognition as sr
    except Exception as exc:
        raise VoiceError("Voice input components load nahi ho sake.") from exc

    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 250
    recognizer.dynamic_energy_threshold = True
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.45)
            audio = recognizer.listen(source, timeout=6, phrase_time_limit=12)
    except sr.WaitTimeoutError:
        return ""
    except (OSError, AttributeError) as exc:
        _LOGGER.info("Microphone unavailable: %s", exc)
        raise VoiceError("Microphone nahi mila. Windows microphone permission aur device check karein.") from exc
    except Exception as exc:
        # PyAudio raises its own PortAudio exception types on device failure.
        _LOGGER.info("Microphone capture failed: %s", exc)
        raise VoiceError("Microphone start nahi ho saka. Device aur privacy permission check karein.") from exc

    language = config.load_settings().voice_language
    try:
        return recognizer.recognize_google(audio, language=language).strip()
    except sr.UnknownValueError:
        return ""
    except sr.RequestError as exc:
        _LOGGER.info("Speech recognition network error: %s", exc)
        raise VoiceError("Speech recognition ke liye internet connection check karein.") from exc
