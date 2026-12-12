"""Deterministic local command detection for safe PC control."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
from typing import Callable

from . import pc_control

HELP_TEXT = (
    "Try these commands:\n"
    "• open chrome / open youtube / open C:\\Users\\YourName\\Documents\n"
    "• volume 35 / volume 0\n"
    "• lock pc / shutdown pc / restart pc / cancel shutdown\n"
    "• clear chat / time / date\n"
    "Ya phir koi bhi sawal Roman Urdu ya English mein poochein."
)


@dataclass
class CommandResult:
    handled: bool
    kind: str = "chat"
    reply: str = ""
    executor: Callable[[], str] | None = None
    confirmation: str | None = None

    def execute(self) -> str:
        return self.executor() if self.executor else self.reply


_SHUTDOWN_PHRASES = {"shutdown", "shutdown pc", "pc band karo", "pc shutdown karo", "computer band karo"}
_RESTART_PHRASES = {"restart", "restart pc", "pc restart karo", "computer restart karo"}
_LOCK_PHRASES = {"lock", "lock pc", "pc lock karo", "computer lock karo"}
_CANCEL_PHRASES = {"cancel shutdown", "abort shutdown", "shutdown cancel karo", "restart cancel karo"}
_CLEAR_PHRASES = {"clear chat", "new chat", "reset chat", "naya chat"}


def _looks_like_path(target: str) -> bool:
    clean = target.strip().strip('"')
    if re.match(r"^[a-zA-Z]:[\\/]", clean):
        return True
    if clean.startswith(("\\\\", "/", "./", "../", "~")):
        return True
    expanded = Path(clean).expanduser()
    return expanded.exists() and ("\\" in clean or "/" in clean)


def detect_command(message: str) -> CommandResult:
    raw = message.strip()
    if not raw:
        return CommandResult(False)
    text = " ".join(raw.lower().split())

    if text in _SHUTDOWN_PHRASES:
        return CommandResult(
            True,
            "shutdown",
            executor=pc_control.shutdown_pc,
            confirmation="PC 30 seconds mein shutdown hoga. Kya aap confirm karte hain?",
        )
    if text in _RESTART_PHRASES:
        return CommandResult(
            True,
            "restart",
            executor=pc_control.restart_pc,
            confirmation="PC 30 seconds mein restart hoga. Kaam save kar liya hai? Confirm karein?",
        )
    if text in _CANCEL_PHRASES:
        return CommandResult(True, "cancel_shutdown", executor=pc_control.cancel_shutdown)
    if text in _LOCK_PHRASES:
        return CommandResult(True, "lock", executor=pc_control.lock_pc)
    if text in _CLEAR_PHRASES:
        return CommandResult(True, "clear_chat")
    if text in {"help", "commands", "command list", "madad"}:
        return CommandResult(True, "help", reply=HELP_TEXT)
    if text in {"time", "what time is it", "time kya hai", "kya time hai"}:
        return CommandResult(True, "time", reply="Abhi " + datetime.now().strftime("%I:%M %p") + " hai.")
    if text in {"date", "today's date", "aaj ki date", "date kya hai"}:
        return CommandResult(True, "date", reply="Aaj " + datetime.now().strftime("%A, %d %B %Y") + " hai.")

    volume = re.fullmatch(r"(?:set\s+)?volume(?:\s+to)?\s+(\d{1,3})\s*%?", text)
    if volume:
        level = int(volume.group(1))
        return CommandResult(True, "volume", executor=lambda: pc_control.set_volume(level))

    opened = re.match(r"^(?:open|launch|start|kholo)\s+(.+)$", raw, re.IGNORECASE)
    if opened:
        target = opened.group(1).strip()
        if not target:
            return CommandResult(True, "help", reply="Kis app, website ya path ko open karna hai?")
        lowered = target.lower().strip('"')
        if lowered in pc_control.APPS or (
            lowered in pc_control.APP_ALIASES and pc_control.APP_ALIASES[lowered] in pc_control.APPS
        ):
            return CommandResult(True, "app", executor=lambda: pc_control.open_app(target))
        if pc_control.normalize_website(target) and not _looks_like_path(target):
            return CommandResult(True, "website", executor=lambda: pc_control.open_website(target))
        if _looks_like_path(target):
            return CommandResult(True, "path", executor=lambda: pc_control.open_file_or_folder(target))
        return CommandResult(True, "app", executor=lambda: pc_control.open_app(target))

    return CommandResult(False)


def handle_command(message: str, *, confirmed: bool = False) -> tuple[bool, str]:
    """Compatibility helper; destructive actions require confirmed=True."""
    command = detect_command(message)
    if not command.handled:
        return False, ""
    if command.confirmation and not confirmed:
        return True, command.confirmation
    return True, command.execute()
