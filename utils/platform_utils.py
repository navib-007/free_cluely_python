"""
Platform-specific utilities.

Provides OS-level functionality like making the window invisible
to screen capture software (Zoom, Teams, OBS, etc.) on Windows.
"""

import sys
import logging

logger = logging.getLogger(__name__)


def is_windows() -> bool:
    return sys.platform == "win32"


def is_macos() -> bool:
    return sys.platform == "darwin"


def is_linux() -> bool:
    return sys.platform.startswith("linux")


def set_window_invisible_to_capture(hwnd: int) -> bool:
    """
    Make a window invisible to screen capture / screen sharing tools.

    Uses the Windows API ``SetWindowDisplayAffinity`` with the
    ``WDA_EXCLUDEFROMCAPTURE`` flag (available on Windows 10 version 2004+).

    When this is set:
    - The window will NOT appear in Zoom / Teams / Discord / OBS screen shares
    - The window will NOT appear in screenshots taken by other apps
    - The window IS still visible on the physical display

    Parameters
    ----------
    hwnd : int
        The native window handle (HWND) of the target window.
        In PyQt6: ``int(window.winId())``

    Returns
    -------
    bool
        True if the call succeeded, False otherwise.
    """
    if not is_windows():
        logger.warning(
            "SetWindowDisplayAffinity is only available on Windows. "
            "Screen-share invisibility is NOT active on this platform."
        )
        return False

    try:
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32

        # WDA_EXCLUDEFROMCAPTURE = 0x00000011
        # Available since Windows 10 version 2004 (build 19041)
        WDA_EXCLUDEFROMCAPTURE = 0x00000011

        result = user32.SetWindowDisplayAffinity(
            wintypes.HWND(hwnd),
            wintypes.DWORD(WDA_EXCLUDEFROMCAPTURE),
        )

        if result:
            logger.info(
                "Window display affinity set — window is now invisible "
                "to screen capture software."
            )
            return True
        else:
            # Fallback: try WDA_MONITOR (older Windows 10 builds)
            WDA_MONITOR = 0x00000001
            result = user32.SetWindowDisplayAffinity(
                wintypes.HWND(hwnd),
                wintypes.DWORD(WDA_MONITOR),
            )
            if result:
                logger.info(
                    "Window display affinity set with WDA_MONITOR fallback — "
                    "window shows black rectangle in screen capture."
                )
                return True

            error_code = ctypes.get_last_error()
            logger.error(
                f"SetWindowDisplayAffinity failed. "
                f"Error code: {error_code}. "
                f"This may require Windows 10 version 2004 or later."
            )
            return False

    except Exception as e:
        logger.error(f"Failed to set window display affinity: {e}")
        return False


def get_screen_geometry() -> tuple[int, int, int, int]:
    """
    Get the primary screen's work area (excluding taskbar).

    Returns
    -------
    tuple[int, int, int, int]
        (x, y, width, height) of the available work area.
    """
    try:
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtGui import QGuiApplication

        app = QApplication.instance() or QGuiApplication.instance()
        if app:
            screen = app.primaryScreen()
            if screen:
                geo = screen.availableGeometry()
                return geo.x(), geo.y(), geo.width(), geo.height()
    except ImportError:
        pass

    # Fallback: use ctypes on Windows
    if is_windows():
        try:
            import ctypes
            user32 = ctypes.windll.user32
            w = user32.GetSystemMetrics(0)
            h = user32.GetSystemMetrics(1)
            return 0, 0, w, h
        except Exception:
            pass

    # Default fallback
    return 0, 0, 1920, 1080


def set_window_click_through(hwnd: int, click_through: bool = True) -> bool:
    """
    Optionally make window click-through (mouse events pass through).

    Useful for making the overlay non-interactive temporarily.

    Parameters
    ----------
    hwnd : int
        The native window handle.
    click_through : bool
        If True, mouse clicks pass through the window.
        If False, window captures mouse events normally.

    Returns
    -------
    bool
        True if successful.
    """
    if not is_windows():
        return False

    try:
        import ctypes

        GWL_EXSTYLE = -20
        WS_EX_TRANSPARENT = 0x00000020
        WS_EX_LAYERED = 0x00080000

        user32 = ctypes.windll.user32
        current_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)

        if click_through:
            new_style = current_style | WS_EX_TRANSPARENT | WS_EX_LAYERED
        else:
            new_style = current_style & ~WS_EX_TRANSPARENT

        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, new_style)
        return True

    except Exception as e:
        logger.error(f"Failed to set click-through: {e}")
        return False
