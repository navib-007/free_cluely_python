"""
System tray icon and context menu.

Creates a small icon in the system notification area with a
right-click context menu for quick access to key actions.
"""

import logging
import threading
from typing import Callable

from PIL import Image, ImageDraw

logger = logging.getLogger(__name__)


class TrayManager:
    """
    Manages the system tray icon and context menu.

    The tray icon runs in its own thread so it doesn't block
    the main Qt event loop.
    """

    def __init__(self) -> None:
        self._tray = None
        self._thread: threading.Thread | None = None
        self._callbacks: dict[str, Callable] = {}
        logger.info("TrayManager initialized")

    def _create_icon_image(self) -> Image.Image:
        """
        Create a simple tray icon programmatically.

        Returns a 64x64 PIL Image with a colored circle.
        """
        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Draw a blue-purple gradient-style circle
        draw.ellipse([4, 4, size - 4, size - 4], fill=(100, 120, 255, 230))
        draw.ellipse([12, 12, size - 12, size - 12], fill=(60, 80, 220, 255))

        # Draw a small "C" letter in the center
        draw.text(
            (size // 2 - 8, size // 2 - 12),
            "C",
            fill=(255, 255, 255, 255),
        )

        return img

    def start(
        self,
        on_show: Callable,
        on_toggle: Callable,
        on_screenshot: Callable,
        on_quit: Callable,
    ) -> None:
        """
        Start the system tray icon in a background thread.

        Parameters
        ----------
        on_show : Callable
            Called when "Show Window" is clicked.
        on_toggle : Callable
            Called when "Toggle Window" is clicked.
        on_screenshot : Callable
            Called when "Take Screenshot" is clicked.
        on_quit : Callable
            Called when "Quit" is clicked.
        """
        self._callbacks = {
            "show": on_show,
            "toggle": on_toggle,
            "screenshot": on_screenshot,
            "quit": on_quit,
        }

        self._thread = threading.Thread(
            target=self._run_tray, daemon=True, name="TrayThread"
        )
        self._thread.start()
        logger.info("System tray started")

    def _run_tray(self) -> None:
        """Run the pystray event loop (blocking, runs in thread)."""
        try:
            import pystray
            from pystray import MenuItem

            icon_image = self._create_icon_image()

            menu = pystray.Menu(
                MenuItem(
                    "Show Window",
                    lambda: self._callbacks["show"](),
                    default=True,  # Double-click action
                ),
                MenuItem(
                    "Toggle Visibility",
                    lambda: self._callbacks["toggle"](),
                ),
                pystray.Menu.SEPARATOR,
                MenuItem(
                    "Take Screenshot (Ctrl+H)",
                    lambda: self._callbacks["screenshot"](),
                ),
                pystray.Menu.SEPARATOR,
                MenuItem(
                    "Quit (Ctrl+Q)",
                    lambda: self._safe_quit(),
                ),
            )

            self._tray = pystray.Icon(
                name="FreeCluely",
                icon=icon_image,
                title="Free Cluely — Ctrl+B to toggle",
                menu=menu,
            )

            self._tray.run()

        except ImportError:
            logger.warning(
                "pystray not installed. System tray icon disabled. "
                "Install with: pip install pystray"
            )
        except Exception as e:
            logger.error(f"Tray icon error: {e}")

    def _safe_quit(self) -> None:
        """Stop the tray and invoke the quit callback."""
        try:
            if self._tray:
                self._tray.stop()
        except Exception:
            pass
        self._callbacks.get("quit", lambda: None)()

    def stop(self) -> None:
        """Stop the system tray icon."""
        try:
            if self._tray:
                self._tray.stop()
                self._tray = None
                logger.info("System tray stopped")
        except Exception as e:
            logger.error(f"Error stopping tray: {e}")
