"""Enumerate visible Windows applications and switch focus on request."""
from __future__ import annotations

import ctypes
import os

IS_WINDOWS = os.name == "nt"
if IS_WINDOWS:
    import win32con
    import win32gui


def _is_cloaked(hwnd: int) -> bool:
    # Skip invisible UWP app surfaces kept alive in the background.
    try:
        value = ctypes.c_uint(0)
        dwmwa_cloaked = 14
        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
            hwnd, dwmwa_cloaked, ctypes.byref(value), ctypes.sizeof(value)
        )
        return result == 0 and value.value != 0
    except Exception:
        return False


def list_open_windows() -> list[tuple[int, str]]:
    if not IS_WINDOWS:
        return []
    windows: list[tuple[int, str]] = []

    def enum_handler(hwnd: int, _ctx: object) -> None:
        try:
            if not win32gui.IsWindowVisible(hwnd) or _is_cloaked(hwnd):
                return
            title = win32gui.GetWindowText(hwnd).strip()
            if not title or title == "Alex AI — AI Assistant":
                return
            class_name = win32gui.GetClassName(hwnd)
            if class_name in {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}:
                return
            style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
            if style & win32con.WS_EX_TOOLWINDOW:
                return
            windows.append((hwnd, title))
        except Exception:
            return

    win32gui.EnumWindows(enum_handler, None)
    windows.sort(key=lambda item: item[1].lower())
    return windows


def focus_window(hwnd: int) -> str | None:
    if not IS_WINDOWS:
        return "Window switching sirf Windows par available hai."
    try:
        if not win32gui.IsWindow(hwnd):
            return "Window ab band ho chuki hai."
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        else:
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
        win32gui.BringWindowToTop(hwnd)
        win32gui.SetForegroundWindow(hwnd)
        return None
    except Exception:
        return "Windows ne foreground switch block kiya. App ko taskbar se select karein."
