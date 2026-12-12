"""Alex AI command-line and GUI entry point."""
from __future__ import annotations

import argparse
import ctypes
import json
import logging
import os
from pathlib import Path
import sys

from . import __version__, config
from .diagnostics import collect_diagnostics, run_network_smoke_test, run_smoke_test


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="AlexAI", description="Alex AI personal desktop assistant")
    parser.add_argument("--version", action="version", version=f"Alex AI {__version__}")
    parser.add_argument("--smoke-test", action="store_true", help="Run non-destructive runtime checks")
    parser.add_argument("--gui-smoke-test", action="store_true", help="Open the UI briefly, verify, and close")
    parser.add_argument("--network-smoke-test", action="store_true", help="Verify the TLS/API path with an invalid probe key")
    parser.add_argument("--diagnostics", action="store_true", help="Print non-sensitive diagnostic information")
    parser.add_argument("--smoke-report", type=Path, help="Write smoke-test JSON to this path")
    return parser


def _enable_windows_dpi_awareness() -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        config.configure_logging()
    except OSError:
        logging.basicConfig(level=logging.INFO)

    if args.smoke_test:
        ok = run_smoke_test(args.smoke_report)
        if not getattr(sys, "frozen", False):
            print("Alex AI smoke test:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    if args.network_smoke_test:
        ok = run_network_smoke_test(args.smoke_report)
        if not getattr(sys, "frozen", False):
            print("Alex AI network path:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    if args.diagnostics:
        payload = json.dumps(collect_diagnostics(), indent=2)
        if args.smoke_report:
            args.smoke_report.parent.mkdir(parents=True, exist_ok=True)
            args.smoke_report.write_text(payload, encoding="utf-8")
        if not getattr(sys, "frozen", False):
            print(payload)
        return 0

    _enable_windows_dpi_awareness()
    try:
        from .gui import AlexApp

        app = AlexApp(
            onboarding=not args.gui_smoke_test,
            smoke_report=args.smoke_report if args.gui_smoke_test else None,
        )
        app.mainloop()
        return 0
    except Exception:
        logging.getLogger(__name__).exception("Fatal startup error")
        if os.name == "nt":
            message = (
                "Alex AI start nahi ho saka.\n\n"
                f"Error log: {config.log_path()}\n"
                "App reinstall karein ya diagnostics report share karein."
            )
            ctypes.windll.user32.MessageBoxW(None, message, "Alex AI — Startup Error", 0x10)
        else:
            raise
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
