"""
Overlay window — the transparent, always-on-top, frameless PyQt6 window.

This is the heart of the application. It:
- Creates a transparent, borderless window that floats above all apps
- Applies SetWindowDisplayAffinity to hide from screen capture/sharing
- Contains a QStackedWidget that switches between QueueView and SolutionView
- Handles window movement, show/hide, and sizing
- Connects all signals from the SolutionProcessor to the UI

Maps to: WindowHelper.ts + App.tsx combined.
"""

import logging
import sys

from PyQt6.QtCore import (
    Qt, QTimer, QPoint, QRect, pyqtSignal, QPropertyAnimation,
    QEasingCurve, QSize,
)
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QStackedWidget,
    QApplication,
)
from PyQt6.QtGui import QPainter, QColor, QBrush, QPen, QFont

from config.settings import (
    WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT,
    WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT,
    WINDOW_START_X, WINDOW_START_Y,
    WINDOW_MOVE_STEP, WINDOW_OPACITY,
    IS_WINDOWS,
)
from ui.styles import MAIN_STYLE, COLORS
from ui.queue_view import QueueView
from ui.solution_view import SolutionView

logger = logging.getLogger(__name__)


class GlassPanel(QWidget):
    """
    Semi-transparent panel with rounded corners drawn via paintEvent.

    This is the inner container that gives the glassmorphism effect.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background fill
        painter.setBrush(QBrush(QColor(15, 15, 25, 224)))  # ~0.88 alpha
        painter.setPen(QPen(QColor(255, 255, 255, 30), 1))  # subtle border

        rect = self.rect().adjusted(0, 0, -1, -1)
        painter.drawRoundedRect(rect, 14, 14)
        painter.end()


class OverlayWindow(QMainWindow):
    """
    The main transparent overlay window.

    Key behaviours
    --------------
    - Transparent background (WA_TranslucentBackground)
    - Always on top of all other windows (WindowStaysOnTopHint)
    - Frameless (no title bar, borders)
    - Hidden from screen capture via Win32 SetWindowDisplayAffinity
    - Skipped in taskbar / dock
    - Moveable via Ctrl+Arrow keys
    - Toggle visibility with Ctrl+B
    """

    # Emitted after the window is first shown (used to apply Win32 API)
    window_ready = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()

        self._is_visible: bool = True
        self._position: QPoint = QPoint(WINDOW_START_X, WINDOW_START_Y)
        self._size: QSize = QSize(WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT)
        self._dragging: bool = False
        self._drag_start: QPoint | None = None

        self._setup_window()
        self._setup_ui()
        self._apply_style()

    # ------------------------------------------------------------------
    # Window Setup
    # ------------------------------------------------------------------

    def _setup_window(self) -> None:
        """Configure window flags and attributes for the overlay."""
        # Frameless, always-on-top, tool window (skips taskbar)
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setWindowFlags(flags)

        # Transparent background
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)

        # Window properties
        self.setMinimumSize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.resize(WINDOW_DEFAULT_WIDTH, WINDOW_DEFAULT_HEIGHT)
        self.move(WINDOW_START_X, WINDOW_START_Y)
        self.setWindowTitle("Free Cluely")
        self.setWindowOpacity(WINDOW_OPACITY)

        # Platform-specific
        if sys.platform == "darwin":
            # macOS: visible on all spaces and full-screen apps
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

        logger.info("Overlay window configured")

    def _setup_ui(self) -> None:
        """Build the internal widget hierarchy."""
        # Glass panel as central widget
        self._glass = GlassPanel(self)
        self.setCentralWidget(self._glass)

        main_layout = QVBoxLayout(self._glass)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Drag handle (invisible, at top of window)
        self._drag_handle = QWidget()
        self._drag_handle.setFixedHeight(8)
        self._drag_handle.setStyleSheet(
            "background: transparent; cursor: move;"
        )
        main_layout.addWidget(self._drag_handle)

        # Stacked widget: Queue ↔ Solution views
        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background: transparent;")

        self._queue_view = QueueView()
        self._solution_view = SolutionView()

        self._stack.addWidget(self._queue_view)    # index 0
        self._stack.addWidget(self._solution_view) # index 1
        self._stack.setCurrentIndex(0)

        main_layout.addWidget(self._stack)

        # Connect view signals
        self._queue_view.screenshot_requested.connect(self._on_screenshot_requested)
        self._queue_view.process_requested.connect(self._on_process_requested)
        self._queue_view.delete_screenshot.connect(self._on_delete_screenshot)
        self._queue_view.reset_requested.connect(self.reset_to_queue)

        self._solution_view.back_to_queue.connect(self.reset_to_queue)
        self._solution_view.debug_requested.connect(self._on_debug_requested)

    def _apply_style(self) -> None:
        """Apply the global stylesheet."""
        self.setStyleSheet(MAIN_STYLE)

    # ------------------------------------------------------------------
    # Screen-share Invisibility (Win32 API)
    # ------------------------------------------------------------------

    def apply_screen_capture_protection(self) -> bool:
        """
        Make this window invisible to screen capture / screen sharing.

        Must be called AFTER the window's native handle is available
        (i.e., after show() has been called once).

        Returns True if protection was applied successfully.
        """
        if not IS_WINDOWS:
            logger.info(
                "Screen capture protection: Windows-only feature. "
                "Skipped on this platform."
            )
            return False

        try:
            hwnd = int(self.winId())
            from utils.platform_utils import set_window_invisible_to_capture
            result = set_window_invisible_to_capture(hwnd)
            if result:
                logger.info("✓ Window is now invisible to screen capture")
            return result
        except Exception as e:
            logger.error(f"Failed to apply screen capture protection: {e}")
            return False

    # ------------------------------------------------------------------
    # View Switching
    # ------------------------------------------------------------------

    def show_queue_view(self) -> None:
        """Switch to the Queue (initial) view."""
        self._stack.setCurrentIndex(0)
        logger.debug("Switched to Queue view")

    def show_solution_view(self) -> None:
        """Switch to the Solution view."""
        self._stack.setCurrentIndex(1)
        logger.debug("Switched to Solution view")

    def reset_to_queue(self) -> None:
        """Reset all state and return to Queue view."""
        self._solution_view.reset()
        self._queue_view.update_screenshots([])
        self.show_queue_view()
        # Signal the app state to clear queues
        if hasattr(self, "_on_reset"):
            self._on_reset()

    # ------------------------------------------------------------------
    # Window Visibility
    # ------------------------------------------------------------------

    def toggle_visibility(self) -> None:
        """Toggle the window between visible and hidden."""
        if self._is_visible:
            self.hide_window()
        else:
            self.show_window()

    def show_window(self) -> None:
        """Show the overlay window."""
        self.move(self._position)
        self.resize(self._size)
        self.show()
        self.raise_()
        self.activateWindow()
        self._is_visible = True
        logger.debug("Window shown")

    def hide_window(self) -> None:
        """Hide the overlay window (save position first)."""
        self._position = self.pos()
        self._size = self.size()
        self.hide()
        self._is_visible = False
        logger.debug("Window hidden")

    def center_and_show(self) -> None:
        """Center on primary screen and show."""
        screen = QApplication.primaryScreen()
        if screen:
            sg = screen.availableGeometry()
            x = sg.x() + (sg.width() - self.width()) // 2
            y = sg.y() + (sg.height() - self.height()) // 2
            self.move(x, y)
        self.show_window()

    def is_window_visible(self) -> bool:
        return self._is_visible

    # ------------------------------------------------------------------
    # Window Movement (Ctrl+Arrow)
    # ------------------------------------------------------------------

    def move_left(self) -> None:
        pos = self.pos()
        new_x = max(-self.width() // 2, pos.x() - WINDOW_MOVE_STEP)
        self.move(new_x, pos.y())

    def move_right(self) -> None:
        screen = QApplication.primaryScreen()
        max_x = (screen.availableGeometry().width() if screen else 1920) - self.width() // 2
        pos = self.pos()
        new_x = min(max_x, pos.x() + WINDOW_MOVE_STEP)
        self.move(new_x, pos.y())

    def move_up(self) -> None:
        pos = self.pos()
        new_y = max(-self.height() // 2, pos.y() - WINDOW_MOVE_STEP)
        self.move(pos.x(), new_y)

    def move_down(self) -> None:
        screen = QApplication.primaryScreen()
        max_y = (screen.availableGeometry().height() if screen else 1080) - self.height() // 2
        pos = self.pos()
        new_y = min(max_y, pos.y() + WINDOW_MOVE_STEP)
        self.move(pos.x(), new_y)

    # ------------------------------------------------------------------
    # Mouse Drag (drag handle at top of window)
    # ------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            # Only start drag if clicking in the top drag area
            if event.position().y() < 20:
                self._dragging = True
                self._drag_start = event.globalPosition().toPoint() - self.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging and self._drag_start:
            new_pos = event.globalPosition().toPoint() - self._drag_start
            self.move(new_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._dragging = False
        self._drag_start = None
        super().mouseReleaseEvent(event)

    # ------------------------------------------------------------------
    # Public UI Update Methods
    # ------------------------------------------------------------------

    @property
    def queue_view(self) -> QueueView:
        return self._queue_view

    @property
    def solution_view(self) -> SolutionView:
        return self._solution_view

    def update_screenshots(self, screenshots: list[dict]) -> None:
        """Update the screenshot strip in queue view."""
        self._queue_view.update_screenshots(screenshots)

    def show_loading(self) -> None:
        """Switch to solution view in loading state."""
        self.show_solution_view()
        self._solution_view.show_loading()

    def show_problem(self, problem_info: dict) -> None:
        """Show extracted problem info in solution view."""
        self.show_solution_view()
        self._solution_view.show_problem(problem_info)

    def show_solution(self, solution_data: dict) -> None:
        """Show AI-generated solution."""
        self._solution_view.show_solution(solution_data)

    def show_error(self, message: str) -> None:
        """Show error in solution view."""
        self._solution_view.show_error(message)

    def show_no_screenshots_toast(self) -> None:
        """Show 'no screenshots' toast in current view."""
        if self._stack.currentIndex() == 0:
            self._queue_view.show_toast(
                "No Screenshots", "Take a screenshot first (Ctrl+H)", "neutral"
            )
        else:
            self._solution_view.show_toast(
                "No Screenshots", "Add a screenshot first", "neutral"
            )

    # ------------------------------------------------------------------
    # Callback placeholders (set by AppState)
    # ------------------------------------------------------------------

    def _on_screenshot_requested(self) -> None:
        """Override by connecting app_state.take_screenshot signal."""
        pass

    def _on_process_requested(self) -> None:
        """Override by connecting app_state.process_screenshots signal."""
        pass

    def _on_delete_screenshot(self, index: int) -> None:
        """Override by connecting app_state.delete_screenshot signal."""
        pass

    def _on_debug_requested(self) -> None:
        """Override by connecting app_state.debug_screenshots signal."""
        pass
