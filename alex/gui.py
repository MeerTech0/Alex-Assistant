"""Alex AI desktop interface — all Tk updates stay on the UI thread."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import logging
import math
import os
from pathlib import Path
import queue
import threading
import tkinter as tk
import webbrowser

import customtkinter as ctk
import psutil

from . import config, grok_client, intent, open_apps, voice

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG = "#0d0707"
PANEL_BG = "#170c0b"
PANEL_HOVER = "#28130f"
CYAN = "#4fd6ff"
CYAN_DIM = "#57372f"
CORE = "#ff643f"
CORE_DIM = "#5c2b1e"
TEXT_MAIN = "#ffe9df"
TEXT_DIM = "#a47769"
GREEN = "#47df8b"
_LOGGER = logging.getLogger(__name__)


class ConfirmDialog(ctk.CTkToplevel):
    def __init__(self, parent: ctk.CTk, message: str, on_confirm, on_cancel) -> None:
        super().__init__(parent)
        self.title("Confirm action — Alex AI")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        self.transient(parent)
        self._on_confirm = on_confirm
        self._on_cancel = on_cancel
        self._center(parent, 460, 220)
        card = ctk.CTkFrame(self, fg_color=PANEL_BG, border_color=CORE_DIM, border_width=1, corner_radius=14)
        card.pack(fill="both", expand=True, padx=16, pady=16)
        ctk.CTkLabel(card, text="CONFIRM SYSTEM ACTION", text_color=CORE,
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=20, pady=(20, 10))
        ctk.CTkLabel(card, text=message, text_color=TEXT_MAIN, wraplength=390, justify="left",
                     font=ctk.CTkFont(size=14)).pack(anchor="w", padx=20, pady=(0, 20))
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=(0, 18))
        ctk.CTkButton(row, text="Cancel", fg_color="transparent", border_color=CYAN_DIM,
                      border_width=1, text_color=TEXT_MAIN, width=120, command=self._cancel).pack(side="right")
        ctk.CTkButton(row, text="Confirm", fg_color=CORE, hover_color="#e94f2c", text_color="#160906",
                      width=120, command=self._confirm).pack(side="right", padx=(0, 10))
        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.after(80, self._activate)

    def _center(self, parent: ctk.CTk, width: int, height: int) -> None:
        parent.update_idletasks()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _activate(self) -> None:
        self.grab_set()
        self.focus_force()

    def _confirm(self) -> None:
        self.destroy()
        self._on_confirm()

    def _cancel(self) -> None:
        self.destroy()
        self._on_cancel()


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, parent: "AlexApp", first_run: bool = False) -> None:
        super().__init__(parent)
        self.title("Settings — Alex AI")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        self.transient(parent)
        self._app = parent
        self._events: queue.Queue[tuple[str, str, bool]] = queue.Queue()
        self._alive = True
        self._first_run = first_run
        self._center(parent, 590, 620)

        card = ctk.CTkFrame(self, fg_color=PANEL_BG, border_color=CYAN_DIM, border_width=1, corner_radius=14)
        card.pack(fill="both", expand=True, padx=16, pady=16)
        ctk.CTkLabel(card, text="WELCOME TO ALEX" if first_run else "CONTROL CENTER SETTINGS",
                     text_color=CYAN, font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=24, pady=(22, 5))
        subtitle = (
            "Connect Groq for AI chat. Local text commands work without a key."
            if first_run else "Your preferences and private Groq connection."
        )
        ctk.CTkLabel(card, text=subtitle, text_color=TEXT_DIM, font=ctk.CTkFont(size=13)).pack(anchor="w", padx=24, pady=(0, 18))

        section = ctk.CTkFrame(card, fg_color=BG, corner_radius=10)
        section.pack(fill="x", padx=24, pady=(0, 14))
        heading = ctk.CTkFrame(section, fg_color="transparent")
        heading.pack(fill="x", padx=16, pady=(14, 6))
        ctk.CTkLabel(heading, text="GROQ API KEY", text_color=TEXT_MAIN,
                     font=ctk.CTkFont(size=12, weight="bold")).pack(side="left")
        ctk.CTkButton(heading, text="Get a key ↗", width=86, height=24, fg_color="transparent",
                      border_color=CYAN_DIM, border_width=1, text_color=CYAN,
                      command=lambda: webbrowser.open(config.GROQ_KEYS_URL, new=2)).pack(side="right")

        saved = config.has_api_key()
        placeholder = "Saved key is active — paste a new key to replace it" if saved else "gsk_••••••••••••••••••••"
        self.key_entry = ctk.CTkEntry(section, placeholder_text=placeholder, show="•", height=40,
                                      fg_color=PANEL_BG, border_color=CYAN_DIM, text_color=TEXT_MAIN)
        self.key_entry.pack(fill="x", padx=16, pady=(4, 8))
        self.show_key = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(section, text="Show while typing", variable=self.show_key,
                        command=self._toggle_key, text_color=TEXT_DIM, fg_color=CYAN,
                        hover_color=CORE_DIM, border_color=CYAN_DIM,
                        font=ctk.CTkFont(size=11)).pack(anchor="w", padx=16, pady=(0, 8))
        storage_text = (
            "Protected by Windows DPAPI. Never included in settings or logs."
            if os.name == "nt" else "Development mode: use GROQ_API_KEY for local testing."
        )
        if config.environment_api_key():
            storage_text = "GROQ_API_KEY environment variable is active and takes priority."
        ctk.CTkLabel(section, text=storage_text, text_color=TEXT_DIM, wraplength=490,
                     justify="left", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=16, pady=(0, 14))

        settings = config.load_settings()
        ctk.CTkLabel(card, text="GROQ MODEL", text_color=TEXT_DIM,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w", padx=28, pady=(0, 5))
        models = list(dict.fromkeys([settings.model, config.DEFAULT_MODEL]))
        self.model_box = ctk.CTkComboBox(card, values=models, height=38, fg_color=BG,
                                         border_color=CYAN_DIM, button_color=PANEL_HOVER,
                                         text_color=TEXT_MAIN, dropdown_fg_color=PANEL_BG)
        self.model_box.set(settings.model)
        self.model_box.pack(fill="x", padx=24, pady=(0, 16))

        voice_row = ctk.CTkFrame(card, fg_color="transparent")
        voice_row.pack(fill="x", padx=28, pady=(0, 10))
        ctk.CTkLabel(voice_row, text="Speak AI replies", text_color=TEXT_MAIN,
                     font=ctk.CTkFont(size=13)).pack(side="left")
        self.voice_var = tk.BooleanVar(value=settings.voice_replies)
        ctk.CTkSwitch(voice_row, text="", variable=self.voice_var, progress_color=CYAN,
                      fg_color=CYAN_DIM).pack(side="right")

        ctk.CTkLabel(card, text="MICROPHONE LANGUAGE", text_color=TEXT_DIM,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w", padx=28, pady=(4, 5))
        language_names = list(config.SUPPORTED_LANGUAGES.values())
        self.language_box = ctk.CTkOptionMenu(card, values=language_names, height=36, fg_color=BG,
                                              button_color=PANEL_HOVER, text_color=TEXT_MAIN,
                                              dropdown_fg_color=PANEL_BG)
        self.language_box.set(config.SUPPORTED_LANGUAGES[settings.voice_language])
        self.language_box.pack(fill="x", padx=24, pady=(0, 12))

        self.status = ctk.CTkLabel(card, text="", text_color=TEXT_DIM, wraplength=500,
                                   justify="left", font=ctk.CTkFont(size=12))
        self.status.pack(anchor="w", padx=28, pady=(0, 8))

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.pack(fill="x", padx=24, pady=(2, 8))
        self.save_button = ctk.CTkButton(buttons, text="Test & save", height=38, fg_color=CYAN,
                                         hover_color="#2bc8dd", text_color="#071318",
                                         font=ctk.CTkFont(weight="bold"), command=self._save)
        self.save_button.pack(side="right")
        ctk.CTkButton(buttons, text="Done", height=38, width=82, fg_color="transparent",
                      border_color=CYAN_DIM, border_width=1, text_color=TEXT_MAIN,
                      command=self._close).pack(side="right", padx=(0, 8))
        self.remove_button = ctk.CTkButton(buttons, text="Remove key", height=38, width=100,
                                           fg_color="transparent", text_color=CORE, hover_color=PANEL_HOVER,
                                           command=self._remove_key, state="normal" if saved else "disabled")
        self.remove_button.pack(side="left")

        ctk.CTkButton(card, text="Open log folder", fg_color="transparent", height=24,
                      text_color=TEXT_DIM, hover_color=PANEL_HOVER,
                      command=self._open_logs).pack(anchor="w", padx=24, pady=(0, 10))
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.after(60, self._activate)
        self.after(80, self._poll)

    def _center(self, parent: ctk.CTk, width: int, height: int) -> None:
        parent.update_idletasks()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _activate(self) -> None:
        self.grab_set()
        self.focus_force()

    def _toggle_key(self) -> None:
        self.key_entry.configure(show="" if self.show_key.get() else "•")

    def _save(self) -> None:
        key = self.key_entry.get().strip()
        model = self.model_box.get().strip()
        language_name = self.language_box.get()
        language = next(
            (code for code, name in config.SUPPORTED_LANGUAGES.items() if name == language_name),
            "ur-PK",
        )
        try:
            settings = config.AppSettings(
                model=model,
                voice_replies=self.voice_var.get(),
                voice_language=language,
                speech_rate=config.load_settings().speech_rate,
            )
            # Validate before launching a worker so errors stay immediate.
            if not model or any(ch in model for ch in "\r\n"):
                raise ValueError("Model name sahi nahi hai.")
            if key:
                config.validate_api_key(key)
        except ValueError as exc:
            self.status.configure(text=str(exc), text_color=CORE)
            return

        self.save_button.configure(state="disabled", text="Testing…" if key else "Saving…")
        self.status.configure(
            text="Checking key and model with Groq…" if key else "Saving preferences…",
            text_color=TEXT_DIM,
        )

        def worker() -> None:
            try:
                tested = False
                if key:
                    grok_client.test_connection(key, model)
                    config.save_api_key(key)
                    tested = True
                config.save_settings(settings)
                self._events.put(("saved", "Connection verified and settings saved." if tested else "Settings saved.", tested))
            except (grok_client.AIClientError, ValueError, OSError) as exc:
                self._events.put(("error", str(exc), False))
            except Exception:
                _LOGGER.exception("Settings save failed")
                self._events.put(("error", "Settings save nahi ho sakin. Logs check karein.", False))

        threading.Thread(target=worker, daemon=True, name="alex-settings").start()

    def _poll(self) -> None:
        if not self._alive:
            return
        try:
            while True:
                kind, message, tested = self._events.get_nowait()
                self.save_button.configure(state="normal", text="Test & save")
                if kind == "saved":
                    self.status.configure(text="✓ " + message, text_color=GREEN)
                    self.key_entry.delete(0, "end")
                    self.key_entry.configure(placeholder_text="Saved key is active — paste a new key to replace it")
                    self.remove_button.configure(state="normal")
                    self._app.settings_changed(tested)
                else:
                    self.status.configure(text=message, text_color=CORE)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _remove_key(self) -> None:
        config.clear_api_key()
        self.key_entry.delete(0, "end")
        self.key_entry.configure(placeholder_text="gsk_••••••••••••••••••••")
        self.remove_button.configure(state="disabled")
        self.status.configure(text="Saved key removed. Environment keys, if set, still apply.", text_color=TEXT_DIM)
        self._app.settings_changed(False)

    def _open_logs(self) -> None:
        folder = config.log_path().parent
        folder.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(folder))  # type: ignore[attr-defined]

    def _close(self) -> None:
        self._alive = False
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()


class AlexApp(ctk.CTk):
    def __init__(self, *, onboarding: bool = True, smoke_report: Path | None = None) -> None:
        super().__init__()
        self.title("Alex AI — AI Assistant")
        screen_w, screen_h = self.winfo_screenwidth(), self.winfo_screenheight()
        width = min(1120, max(900, screen_w - 100))
        height = min(740, max(570, screen_h - 135))
        x, y = max(0, (screen_w - width) // 2), max(0, (screen_h - height) // 2 - 18)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(min(960, width), min(620, height))
        self.configure(fg_color=BG)
        try:
            self.iconbitmap(str(config.resource_path("assets/alex.ico")))
        except tk.TclError:
            pass

        self.state_text = "IDLE"
        self._exchanges = 0
        self._scan_angle = 0
        self._pulse_phase = 0.0
        self._start_time = datetime.now()
        self._events: queue.Queue[tuple] = queue.Queue()
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="alex-work")
        self._voice_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="alex-voice")
        self._busy = False
        self._closing = False
        self._apps_loading = False
        self._settings_window: SettingsDialog | None = None
        self._smoke_report = smoke_report

        self._build_header()
        self._build_body()
        self._build_command_channel()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.report_callback_exception = self._tk_exception

        self._tick_clock()
        self._tick_stats()
        self._animate_core()
        self._poll_events()
        self.refresh_apps()
        self.after(8000, self._auto_refresh_apps)
        self._update_connection()
        self.log("ALEX", "Hello! Main Alex hoon. Bolo ya type karo — 'help' se commands dekho.")
        if not config.has_api_key():
            self.log("SYSTEM", "Local commands ready hain. AI chat ke liye Settings mein apni Groq API key add karein.")
        if onboarding and not config.has_api_key() and os.environ.get("ALEX_DISABLE_ONBOARDING") != "1":
            self.after(650, self.open_settings)
        if smoke_report is not None:
            self.after(2200, self._complete_gui_smoke)

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color=BG, height=62, corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)
        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left", padx=20, pady=10)
        ctk.CTkLabel(left, text="◆", text_color=CYAN, font=ctk.CTkFont(size=24)).pack(side="left", padx=(0, 10))
        title_box = ctk.CTkFrame(left, fg_color="transparent")
        title_box.pack(side="left")
        ctk.CTkLabel(title_box, text="ALEX", text_color=TEXT_MAIN,
                     font=ctk.CTkFont(size=19, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(title_box, text=f"PERSONAL AI  /  v{config.APP_VERSION}", text_color=TEXT_DIM,
                     font=ctk.CTkFont(size=10)).pack(anchor="w")

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.pack(side="right", padx=20, pady=10)
        ctk.CTkButton(right, text="⚙  SETTINGS", width=104, height=30, fg_color=PANEL_BG,
                      border_color=CYAN_DIM, border_width=1, text_color=TEXT_MAIN,
                      hover_color=PANEL_HOVER, command=self.open_settings).pack(side="right", padx=(16, 0))
        self.clock_label = ctk.CTkLabel(right, text="", text_color=TEXT_DIM, font=ctk.CTkFont(size=11))
        self.clock_label.pack(side="right", padx=(14, 0))
        self.connection_dot = ctk.CTkLabel(right, text="●", text_color=CYAN, font=ctk.CTkFont(size=12))
        self.connection_dot.pack(side="right")
        self.connection_label = ctk.CTkLabel(right, text="LOCAL MODE   ", text_color=TEXT_DIM,
                                             font=ctk.CTkFont(size=10, weight="bold"))
        self.connection_label.pack(side="right")
        ctk.CTkFrame(self, fg_color=CYAN_DIM, height=1, corner_radius=0).pack(fill="x")

    def _build_body(self) -> None:
        body = ctk.CTkFrame(self, fg_color=BG)
        body.pack(fill="both", expand=True, padx=20, pady=(12, 10))
        body.grid_columnconfigure(0, weight=0, minsize=190)
        body.grid_columnconfigure(1, weight=1, minsize=390)
        body.grid_columnconfigure(2, weight=0, minsize=215)
        body.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(body, fg_color=PANEL_BG, border_color=CYAN_DIM, border_width=1,
                            corner_radius=10, width=190)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        ctk.CTkLabel(left, text="SYSTEM STATUS", text_color=CYAN,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w", padx=14, pady=(14, 10))
        self.cpu_label = self._stat_row(left, "CPU LOAD", "-- %")
        self.ram_label = self._stat_row(left, "MEMORY", "-- %")
        self.model_label = self._stat_row(left, "MODEL", config.load_settings().model, small=True)
        self.api_label = self._stat_row(left, "AI CONNECTION", "Not configured", small=True)
        ctk.CTkFrame(left, fg_color=CYAN_DIM, height=1).pack(fill="x", padx=14, pady=(16, 12))
        ctk.CTkLabel(left, text="QUICK COMMANDS", text_color=CYAN,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w", padx=14, pady=(0, 8))
        for label, command in [
            ("Open YouTube", "open youtube"),
            ("Open Explorer", "open file explorer"),
            ("Set volume 35%", "volume 35"),
            ("Command guide", "help"),
        ]:
            ctk.CTkButton(left, text=label, anchor="w", height=31, fg_color="transparent",
                          border_color=CYAN_DIM, border_width=1, text_color=TEXT_MAIN,
                          hover_color=PANEL_HOVER, font=ctk.CTkFont(size=11),
                          command=lambda value=command: self.submit_message(value)).pack(fill="x", padx=12, pady=3)

        center = ctk.CTkFrame(body, fg_color="transparent")
        center.grid(row=0, column=1, sticky="nsew")
        self.canvas = tk.Canvas(center, width=300, height=270, bg=BG, highlightthickness=0)
        self.canvas.pack(pady=(0, 0))
        self._draw_core()
        self.status_label = ctk.CTkLabel(center, text="Awaiting your instruction", text_color=TEXT_DIM,
                                         font=ctk.CTkFont(size=11))
        self.status_label.pack(pady=(0, 7))
        log_header = ctk.CTkFrame(center, fg_color="transparent")
        log_header.pack(fill="x", padx=4, pady=(0, 4))
        ctk.CTkLabel(log_header, text="ACTIVITY LOG", text_color=TEXT_DIM,
                     font=ctk.CTkFont(size=10, weight="bold")).pack(side="left")
        ctk.CTkButton(log_header, text="New chat", width=72, height=22, fg_color="transparent",
                      text_color=CYAN, hover_color=PANEL_HOVER, font=ctk.CTkFont(size=10),
                      command=self.clear_chat).pack(side="right")
        self.log_box = ctk.CTkTextbox(center, fg_color=PANEL_BG, text_color=TEXT_MAIN,
                                      font=ctk.CTkFont(family="Consolas", size=12), wrap="word",
                                      border_color=CYAN_DIM, border_width=1, corner_radius=10,
                                      scrollbar_button_color=CYAN_DIM)
        self.log_box.pack(fill="both", expand=True, padx=4)
        self.log_box.configure(state="disabled")

        right = ctk.CTkFrame(body, fg_color=PANEL_BG, border_color=CYAN_DIM, border_width=1,
                             corner_radius=10, width=215)
        right.grid(row=0, column=2, sticky="nsew", padx=(14, 0))
        ctk.CTkLabel(right, text="SESSION", text_color=CYAN,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w", padx=14, pady=(14, 6))
        self.turns_label = self._stat_row(right, "EXCHANGES", "0")
        self.uptime_label = self._stat_row(right, "UPTIME", "00:00:00")
        apps_header = ctk.CTkFrame(right, fg_color="transparent")
        apps_header.pack(fill="x", padx=14, pady=(14, 6))
        ctk.CTkLabel(apps_header, text="RUNNING APPS", text_color=CYAN,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(side="left")
        self.refresh_button = ctk.CTkButton(apps_header, text="⟳", width=26, height=22, fg_color=PANEL_BG,
                                            border_color=CYAN_DIM, border_width=1, text_color=CYAN,
                                            command=self.refresh_apps)
        self.refresh_button.pack(side="right")
        self.apps_frame = ctk.CTkScrollableFrame(right, fg_color=BG, width=180,
                                                 scrollbar_button_color=CYAN_DIM)
        self.apps_frame.pack(fill="both", expand=True, padx=10, pady=(0, 12))

    def _stat_row(self, parent, label: str, value: str, small: bool = False):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=5)
        ctk.CTkLabel(row, text=label, text_color=TEXT_DIM, font=ctk.CTkFont(size=10)).pack(anchor="w")
        val = ctk.CTkLabel(row, text=value, text_color=TEXT_MAIN, wraplength=160, justify="left",
                           font=ctk.CTkFont(size=12 if small else 16, weight="bold"))
        val.pack(anchor="w")
        return val

    def _draw_core(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        cx, cy = 150, 134
        outer = 122
        canvas.create_oval(cx - outer, cy - outer, cx + outer, cy + outer,
                           outline=CYAN, dash=(2, 5))
        for index in range(36):
            angle = math.radians(index * 10)
            length = 9 if index % 3 == 0 else 5
            canvas.create_line(
                cx + (outer - length) * math.cos(angle), cy + (outer - length) * math.sin(angle),
                cx + outer * math.cos(angle), cy + outer * math.sin(angle), fill=CYAN_DIM,
            )
        middle = 91
        canvas.create_oval(cx - middle, cy - middle, cx + middle, cy + middle, outline=CORE_DIM)
        canvas.create_arc(cx - middle, cy - middle, cx + middle, cy + middle,
                          start=self._scan_angle, extent=55, style="arc", outline=CORE, width=3)
        inner = 45
        canvas.create_oval(cx - inner, cy - inner, cx + inner, cy + inner, outline=CORE, width=2)
        pulse = 11 + 3 * math.sin(self._pulse_phase)
        for radius, shade in [(pulse + 13, "#4a1d13"), (pulse + 6, "#a3341c"), (pulse, CORE)]:
            canvas.create_oval(cx - radius, cy - radius, cx + radius, cy + radius, fill=shade, outline="")
        for degrees, color, distance in [(35, "#ad82ff", outer - 16), (205, "#ffb648", middle - 9)]:
            angle = math.radians(degrees)
            x, y = cx + distance * math.cos(angle), cy + distance * math.sin(angle)
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill=color, outline="")
        canvas.create_text(cx, cy - middle - 12, text="COGNITIVE CORE", fill=TEXT_DIM, font=("Consolas", 9))
        canvas.create_text(cx, cy + inner + 18, text=self.state_text, fill=CYAN, font=("Consolas", 11, "bold"))

    def _build_command_channel(self) -> None:
        channel = ctk.CTkFrame(self, fg_color=PANEL_BG, border_color=CYAN_DIM, border_width=1, corner_radius=12)
        channel.pack(fill="x", padx=20, pady=(0, 18))
        top = ctk.CTkFrame(channel, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(10, 6))
        ctk.CTkLabel(top, text="COMMAND CHANNEL", text_color=CYAN,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(side="left")
        ctk.CTkLabel(top, text="VOICE + TEXT  /  ROMAN URDU + ENGLISH", text_color=TEXT_DIM,
                     font=ctk.CTkFont(size=10)).pack(side="right")
        row = ctk.CTkFrame(channel, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(0, 12))
        self.mic_button = ctk.CTkButton(row, text="◉  VOICE", width=100, height=40, fg_color=BG,
                                        border_color=CYAN, border_width=1, text_color=CYAN,
                                        hover_color="#132a33", command=self.voice_input)
        self.mic_button.pack(side="left", padx=(0, 10))
        self.entry = ctk.CTkEntry(row, placeholder_text="Ask anything, or type 'help' for PC commands…",
                                  fg_color=BG, border_color=CYAN_DIM, text_color=TEXT_MAIN, height=40)
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry.bind("<Return>", lambda _event: self.send_message())
        self.send_button = ctk.CTkButton(row, text="SEND  ➤", width=96, height=40, fg_color=CYAN,
                                         text_color="#06131a", hover_color="#2bc8dd",
                                         font=ctk.CTkFont(weight="bold"), command=self.send_message)
        self.send_button.pack(side="left")

    def log(self, sender: str, text: str) -> None:
        if self._closing:
            return
        self.log_box.configure(state="normal")
        try:
            if int(self.log_box.index("end-1c").split(".")[0]) > 450:
                self.log_box.delete("1.0", "101.0")
            self.log_box.insert("end", f"[{sender}] {text.strip()}\n\n")
            self.log_box.see("end")
        finally:
            self.log_box.configure(state="disabled")

    def set_state(self, text: str, status: str) -> None:
        self.state_text = text
        self.status_label.configure(text=status)
        self._draw_core()

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        state = "disabled" if busy else "normal"
        self.send_button.configure(state=state)
        self.mic_button.configure(state=state)
        self.entry.configure(state=state)

    def send_message(self) -> None:
        if self._busy:
            return
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self.submit_message(text)

    def submit_message(self, user_text: str) -> None:
        text = user_text.strip()
        if not text or self._busy:
            return
        command = intent.detect_command(text)
        if command.kind == "clear_chat":
            self.clear_chat()
            return
        self.log("YOU", text)
        if command.confirmation:
            self.set_state("CONFIRM", "Confirmation required")
            ConfirmDialog(
                self,
                command.confirmation,
                lambda: self._start_command(text, command),
                self._action_cancelled,
            )
            return
        self._start_command(text, command)

    def _action_cancelled(self) -> None:
        self.log("SYSTEM", "System action cancel kar diya.")
        self.set_state("IDLE", "Awaiting your instruction")

    def _start_command(self, user_text: str, command: intent.CommandResult) -> None:
        if not command.handled and not config.has_api_key():
            message = "AI chat ke liye apni Groq API key add karein. Local commands abhi bhi use kar sakte hain."
            self.log("SYSTEM", message)
            self.set_state("SETUP", "Add a Groq key for AI chat")
            self.open_settings()
            return
        self._set_busy(True)
        self.set_state("THINKING" if not command.handled else "WORKING",
                       "Thinking with Groq…" if not command.handled else "Running local command…")
        speak_reply = command.kind != "lock"

        def worker() -> None:
            try:
                reply = grok_client.ask_grok(user_text) if not command.handled else command.execute()
                self._events.put(("reply", reply, speak_reply))
            except grok_client.AIClientError as exc:
                self._events.put(("ai_error", str(exc), exc.code))
            except Exception:
                _LOGGER.exception("Command worker failed")
                self._events.put(("ai_error", "Command complete nahi ho saka. Dobara koshish karein.", "local"))

        self._executor.submit(worker)

    def voice_input(self) -> None:
        if self._busy:
            return
        self._set_busy(True)
        self.set_state("LISTENING", "Sun raha hoon… mic mein bolein")

        def worker() -> None:
            try:
                self._events.put(("heard", voice.listen()))
            except voice.VoiceError as exc:
                self._events.put(("voice_error", str(exc)))
            except Exception:
                _LOGGER.exception("Voice worker failed")
                self._events.put(("voice_error", "Voice input start nahi ho saka."))

        self._voice_executor.submit(worker)

    def _poll_events(self) -> None:
        if self._closing:
            return
        try:
            while True:
                event = self._events.get_nowait()
                kind = event[0]
                if kind == "reply":
                    _, reply, speak_reply = event
                    self._exchanges += 1
                    self.turns_label.configure(text=str(self._exchanges))
                    self.log("ALEX", reply)
                    self._set_busy(False)
                    self.set_state("IDLE", "Awaiting your instruction")
                    if speak_reply and config.load_settings().voice_replies:
                        self._speak_async(reply)
                elif kind == "ai_error":
                    _, message, code = event
                    self.log("SYSTEM", message)
                    self._set_busy(False)
                    self.set_state("IDLE", "Awaiting your instruction")
                    if code in {"missing_key", "authentication"}:
                        self.open_settings()
                elif kind == "heard":
                    self._set_busy(False)
                    self.set_state("IDLE", "Awaiting your instruction")
                    if event[1]:
                        self.submit_message(event[1])
                    else:
                        self.status_label.configure(text="Kuch sunai nahi diya — dobara try karein.")
                elif kind == "voice_error":
                    self.log("SYSTEM", event[1])
                    self._set_busy(False)
                    self.set_state("IDLE", "Voice unavailable — type a command")
                elif kind == "speech_notice":
                    self.status_label.configure(text=event[1])
                elif kind == "apps":
                    self._render_apps(event[1])
        except queue.Empty:
            pass
        self.after(60, self._poll_events)

    def _speak_async(self, text: str) -> None:
        def worker() -> None:
            try:
                voice.speak(text)
            except voice.VoiceError as exc:
                self._events.put(("speech_notice", str(exc)))

        self._voice_executor.submit(worker)

    def clear_chat(self) -> None:
        grok_client.reset_conversation()
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        self._exchanges = 0
        self.turns_label.configure(text="0")
        self.set_state("IDLE", "Fresh conversation ready")
        self.log("ALEX", "Naya conversation ready hai. Kya madad karoon?")

    def open_settings(self) -> None:
        if self._settings_window is not None and self._settings_window.winfo_exists():
            self._settings_window.focus_force()
            return
        self._settings_window = SettingsDialog(self, first_run=not config.has_api_key())

    def settings_changed(self, tested: bool) -> None:
        self._update_connection()
        self.model_label.configure(text=config.load_settings().model)
        if tested:
            self.log("SYSTEM", "Groq connection verified. AI chat ready hai.")

    def _update_connection(self) -> None:
        if config.has_api_key():
            self.connection_dot.configure(text_color=GREEN)
            self.connection_label.configure(text="API KEY READY   ")
            source = "Environment key" if config.credential_source() == "environment" else "Key encrypted"
            self.api_label.configure(text=source, text_color=GREEN)
        else:
            self.connection_dot.configure(text_color=CYAN)
            self.connection_label.configure(text="LOCAL MODE   ")
            self.api_label.configure(text="Not configured", text_color=TEXT_MAIN)

    def refresh_apps(self) -> None:
        if self._apps_loading or self._closing:
            return
        self._apps_loading = True
        self.refresh_button.configure(state="disabled")

        def worker() -> None:
            try:
                windows = open_apps.list_open_windows()
            except Exception:
                _LOGGER.exception("Window enumeration failed")
                windows = []
            self._events.put(("apps", windows))

        self._executor.submit(worker)

    def _render_apps(self, windows: list[tuple[int, str]]) -> None:
        self._apps_loading = False
        if self._closing:
            return
        self.refresh_button.configure(state="normal")
        for widget in self.apps_frame.winfo_children():
            widget.destroy()
        if not windows:
            ctk.CTkLabel(self.apps_frame, text="No other app windows found", text_color=TEXT_DIM,
                         font=ctk.CTkFont(size=11), wraplength=160).pack(anchor="w", pady=6)
            return
        for hwnd, title in windows[:45]:
            label = title if len(title) <= 27 else title[:25] + "…"
            button = ctk.CTkButton(
                self.apps_frame, text=label, anchor="w", height=29, fg_color="transparent",
                hover_color=PANEL_HOVER, border_color=CYAN_DIM, border_width=1,
                text_color=TEXT_MAIN, font=ctk.CTkFont(size=10),
                command=lambda handle=hwnd: self.switch_to_window(handle),
            )
            button.pack(fill="x", pady=2)

    def switch_to_window(self, hwnd: int) -> None:
        error = open_apps.focus_window(hwnd)
        if error:
            self.log("SYSTEM", error)
            self.refresh_apps()

    def _tick_clock(self) -> None:
        if self._closing:
            return
        self.clock_label.configure(text=datetime.now().strftime("%H:%M:%S"))
        self.after(1000, self._tick_clock)

    def _tick_stats(self) -> None:
        if self._closing:
            return
        try:
            self.cpu_label.configure(text=f"{psutil.cpu_percent():.0f} %")
            self.ram_label.configure(text=f"{psutil.virtual_memory().percent:.0f} %")
        except Exception:
            pass
        total = int((datetime.now() - self._start_time).total_seconds())
        hours, remainder = divmod(total, 3600)
        minutes, seconds = divmod(remainder, 60)
        self.uptime_label.configure(text=f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        self.after(1000, self._tick_stats)

    def _animate_core(self) -> None:
        if self._closing:
            return
        self._scan_angle = (self._scan_angle + 3) % 360
        self._pulse_phase += 0.15
        self._draw_core()
        self.after(50, self._animate_core)

    def _auto_refresh_apps(self) -> None:
        if self._closing:
            return
        self.refresh_apps()
        self.after(8000, self._auto_refresh_apps)

    def _tk_exception(self, exc_type, exc_value, exc_traceback) -> None:
        _LOGGER.error("Tk callback error", exc_info=(exc_type, exc_value, exc_traceback))
        try:
            self._set_busy(False)
            self.set_state("ERROR", "A UI error occurred — see log")
        except Exception:
            pass

    def _complete_gui_smoke(self) -> None:
        report = {
            "ok": True,
            "mode": "gui-smoke",
            "title": self.title(),
            "size": self.geometry(),
            "widgets_ready": all([
                self.log_box.winfo_exists(), self.entry.winfo_exists(), self.canvas.winfo_exists()
            ]),
        }
        try:
            assert self._smoke_report is not None
            self._smoke_report.parent.mkdir(parents=True, exist_ok=True)
            self._smoke_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
        finally:
            self.close()

    def close(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._executor.shutdown(wait=False, cancel_futures=True)
        self._voice_executor.shutdown(wait=False, cancel_futures=True)
        grok_client._assistant.close()
        self.destroy()
