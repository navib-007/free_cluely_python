"""
Free Cluely Python — Entry Point

Run with:
    python run.py

Or in debug mode:
    python run.py --debug

The app starts as a transparent, always-on-top overlay window.
Use Ctrl+B to toggle visibility, Ctrl+H to take screenshots,
and Ctrl+Enter to analyze with AI.
"""

import argparse
import logging
import sys
import os

# ── Make sure the project root is on sys.path ────────────────────────
sys.path.insert(0, os.path.dirname(__file__))


def setup_logging(debug: bool = False) -> None:
    """Configure logging output."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # Suppress noisy third-party loggers in non-debug mode
    if not debug:
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)
        logging.getLogger("PIL").setLevel(logging.WARNING)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Free Cluely — Invisible AI Interview Assistant"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )
    parser.add_argument(
        "--provider",
        choices=["gemini", "ollama"],
        default=None,
        help="Override AI provider (gemini or ollama)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(args.debug)

    logger = logging.getLogger("run")
    logger.info("=" * 50)
    logger.info("  Free Cluely Python — Starting up")
    logger.info("=" * 50)

    # ── Validate configuration ───────────────────────────────────────
    from config.settings import validate_config
    warnings = validate_config()
    for w in warnings:
        logger.warning(f"Config warning: {w}")

    # ── Handle provider override from CLI ────────────────────────────
    if args.provider == "ollama":
        os.environ["USE_OLLAMA"] = "true"
    elif args.provider == "gemini":
        os.environ["USE_OLLAMA"] = "false"

    # ── Initialize screenshot directories ───────────────────────────
    from utils.file_utils import init_screenshot_dirs
    init_screenshot_dirs()

    # ── Create PyQt6 application ─────────────────────────────────────
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QFont

    # Must be created before any other Qt objects
    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName("Free Cluely")
    qt_app.setApplicationVersion("1.0.0")

    # High DPI support
    qt_app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    # Set default font
    font = QFont("Segoe UI", 11)
    qt_app.setFont(font)

    # ── Create overlay window ────────────────────────────────────────
    from ui.overlay_window import OverlayWindow
    window = OverlayWindow()

    # ── Create and wire AppState ─────────────────────────────────────
    from core.app import AppState
    app_state = AppState.get_instance()
    app_state.set_window(window)

    # ── Show window ──────────────────────────────────────────────────
    window.show()
    window.raise_()
    window.activateWindow()

    # ── Initialize after window is shown (hotkeys, tray, Win32 API) ──
    from PyQt6.QtCore import QTimer
    QTimer.singleShot(300, app_state.initialize)

    # ── Print startup info to console ────────────────────────────────
    logger.info("Overlay window launched")
    logger.info("  Ctrl+H        → Take screenshot")
    logger.info("  Ctrl+Enter    → Analyze with AI")
    logger.info("  Ctrl+B        → Toggle visibility")
    logger.info("  Ctrl+R        → Reset")
    logger.info("  Ctrl+Arrows   → Move window")
    logger.info("  Ctrl+Q        → Quit")
    logger.info("-" * 50)

    # ── Run event loop ───────────────────────────────────────────────
    exit_code = qt_app.exec()

    # ── Cleanup on exit ──────────────────────────────────────────────
    logger.info("Application exiting")
    from utils.file_utils import cleanup_temp_files
    cleanup_temp_files()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
