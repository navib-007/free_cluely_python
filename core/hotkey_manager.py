"""
Global keyboard shortcut management.

Registers system-wide hotkeys that work even when the app window
is not focused (critical for interview overlay use).
Uses the ``keyboard`` library for cross-platform support.
"""

import logging
from typing import Callable

import keyboard

logger = logging.getLogger(__name__)


class HotkeyManager:
    """
    Manages global keyboard shortcuts.

    All shortcuts are registered at the OS level so they work
    regardless of which application has focus.

    Default Shortcuts
    -----------------
    - ``Ctrl+H``             : Take screenshot
    - ``Ctrl+Enter``         : Process screenshots (send to AI)
    - ``Ctrl+B``             : Toggle window visibility
    - ``Ctrl+R``             : Reset queues & view
    - ``Ctrl+Left``          : Move window left
    - ``Ctrl+Right``         : Move window right
    - ``Ctrl+Up``            : Move window up
    - ``Ctrl+Down``          : Move window down
    - ``Ctrl+Shift+Space``   : Center & show window
    - ``Ctrl+Q``             : Quit application
    """

    def __init__(self) -> None:
        self._registered_hotkeys: list[str] = []
        self._callbacks: dict[str, Callable] = {}
        logger.info("HotkeyManager initialized")

    def register_all(
        self,
        on_screenshot: Callable,
        on_process: Callable,
        on_toggle: Callable,
        on_reset: Callable,
        on_move_left: Callable,
        on_move_right: Callable,
        on_move_up: Callable,
        on_move_down: Callable,
        on_center_show: Callable,
        on_quit: Callable,
    ) -> None:
        """
        Register all global keyboard shortcuts.

        Parameters
        ----------
        on_screenshot : Callable
            Handler for Ctrl+H (take screenshot).
        on_process : Callable
            Handler for Ctrl+Enter (process screenshots).
        on_toggle : Callable
            Handler for Ctrl+B (toggle window visibility).
        on_reset : Callable
            Handler for Ctrl+R (reset queues).
        on_move_left/right/up/down : Callable
            Handlers for Ctrl+Arrow keys (move window).
        on_center_show : Callable
            Handler for Ctrl+Shift+Space (center and show window).
        on_quit : Callable
            Handler for Ctrl+Q (quit app).
        """
        shortcuts = {
            "ctrl+h": on_screenshot,
            "ctrl+enter": on_process,
            "ctrl+b": on_toggle,
            "ctrl+r": on_reset,
            "ctrl+left": on_move_left,
            "ctrl+right": on_move_right,
            "ctrl+up": on_move_up,
            "ctrl+down": on_move_down,
            "ctrl+shift+space": on_center_show,
            "ctrl+q": on_quit,
        }

        for hotkey, callback in shortcuts.items():
            self._register_single(hotkey, callback)

        logger.info(
            f"Registered {len(self._registered_hotkeys)} global shortcuts"
        )

    def _register_single(self, hotkey: str, callback: Callable) -> None:
        """Register a single global hotkey."""
        try:
            keyboard.add_hotkey(
                hotkey,
                callback,
                suppress=True,  # Prevent the key from reaching other apps
            )
            self._registered_hotkeys.append(hotkey)
            self._callbacks[hotkey] = callback
            logger.debug(f"Registered hotkey: {hotkey}")
        except Exception as e:
            logger.error(f"Failed to register hotkey '{hotkey}': {e}")

    def unregister_all(self) -> None:
        """Unregister all global keyboard shortcuts."""
        try:
            for hotkey in self._registered_hotkeys:
                try:
                    keyboard.remove_hotkey(hotkey)
                except (KeyError, ValueError):
                    pass  # Already removed
            self._registered_hotkeys.clear()
            self._callbacks.clear()
            logger.info("All global shortcuts unregistered")
        except Exception as e:
            logger.error(f"Error unregistering shortcuts: {e}")

    def is_registered(self, hotkey: str) -> bool:
        """Check if a hotkey is currently registered."""
        return hotkey in self._registered_hotkeys
