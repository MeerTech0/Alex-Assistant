"""Thread-safe Groq chat client (the filename is kept from the original project)."""
from __future__ import annotations

import logging
import threading

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    OpenAI,
    RateLimitError,
)

from . import config

_LOGGER = logging.getLogger(__name__)
_MAX_HISTORY_MESSAGES = 24


class AIClientError(RuntimeError):
    """A safe, user-facing AI error without credentials or HTTP headers."""

    def __init__(self, message: str, code: str = "api_error") -> None:
        super().__init__(message)
        self.code = code


def system_prompt() -> str:
    return (
        f"Tum {config.ASSISTANT_NAME} ho, ek helpful personal desktop assistant, "
        "Jarvis ki tarah smart aur seedha jawab dene wala. Agar user Roman Urdu/Hindi "
        "mein baat kare to usi mein, dost jaise andaaz mein jawab do. English ho to "
        "English mein jawab do. Jawab concise rakho jab tak detail na maangi jaye. "
        "Tumne sirf woh PC actions perform kiye hain jo app ka local command log "
        "confirm kare; apne aap koi system action complete hone ka dawa mat karo."
    )


def _new_client(api_key: str) -> OpenAI:
    return OpenAI(
        api_key=api_key,
        base_url=config.GROQ_BASE_URL,
        timeout=45.0,
        max_retries=1,
    )


def _friendly_error(exc: Exception) -> AIClientError:
    if isinstance(exc, AuthenticationError):
        return AIClientError(
            "Groq API key reject ho gayi. Settings mein nayi/sahi key save karein.",
            "authentication",
        )
    if isinstance(exc, RateLimitError):
        return AIClientError(
            "Groq rate limit ya quota reach ho gaya. Thori der baad try karein ya Groq usage check karein.",
            "rate_limit",
        )
    if isinstance(exc, (APITimeoutError, APIConnectionError)):
        return AIClientError(
            "Groq se connection nahi ban saka. Internet check karke dobara koshish karein.",
            "connection",
        )
    if isinstance(exc, BadRequestError):
        return AIClientError(
            "Groq is request/model ko accept nahi kar raha. Settings mein model naam check karein.",
            "bad_request",
        )
    if isinstance(exc, APIStatusError):
        _LOGGER.warning("Groq HTTP error %s", exc.status_code)
        return AIClientError(
            f"Groq service abhi jawab nahi de rahi (HTTP {exc.status_code}). Dobara koshish karein.",
            "service",
        )
    _LOGGER.exception("Unexpected Groq client failure", exc_info=exc)
    return AIClientError("AI response nahi mil saka. Dobara koshish karein.")


class GroqAssistant:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._client: OpenAI | None = None
        self._client_key = ""
        self._history: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt()}
        ]

    def _get_client(self, api_key: str) -> OpenAI:
        if self._client is None or self._client_key != api_key:
            if self._client is not None:
                self._client.close()
            self._client = _new_client(api_key)
            self._client_key = api_key
        return self._client

    def ask(self, user_message: str) -> str:
        message = user_message.strip()
        if not message:
            return ""
        api_key = config.get_api_key()
        if not api_key:
            raise AIClientError(
                "AI chat ke liye Settings mein apni Groq API key add karein. Local PC commands bina key ke chalte hain.",
                "missing_key",
            )
        settings = config.load_settings()
        with self._lock:
            self._history.append({"role": "user", "content": message})
            try:
                response = self._get_client(api_key).chat.completions.create(
                    model=settings.model,
                    messages=self._history,
                    max_tokens=800,
                    temperature=0.7,
                )
                reply = (response.choices[0].message.content or "").strip()
                if not reply:
                    raise AIClientError("Groq ne khaali response bheja. Dobara koshish karein.")
                self._history.append({"role": "assistant", "content": reply})
                self._history = [self._history[0], *self._history[-_MAX_HISTORY_MESSAGES:]]
                return reply
            except AIClientError:
                self._history.pop()
                raise
            except Exception as exc:
                self._history.pop()
                raise _friendly_error(exc) from exc

    def reset(self) -> None:
        with self._lock:
            self._history = [{"role": "system", "content": system_prompt()}]

    def close(self) -> None:
        with self._lock:
            if self._client is not None:
                self._client.close()
                self._client = None
                self._client_key = ""


_assistant = GroqAssistant()


def ask_grok(user_message: str) -> str:
    """Backward-compatible entry point used by the original project."""
    return _assistant.ask(user_message)


def reset_conversation() -> None:
    _assistant.reset()


def test_connection(api_key: str, model: str) -> bool:
    clean_key = config.validate_api_key(api_key)
    if not model.strip():
        raise AIClientError("Model naam khaali nahi ho sakta.", "bad_request")
    client = _new_client(clean_key)
    try:
        client.models.retrieve(model.strip(), extra_headers={"Cache-Control": "no-cache"})
        return True
    except Exception as exc:
        raise _friendly_error(exc) from exc
    finally:
        client.close()
