"""
AppState — the singleton orchestrator that wires everything together.

Acts as the central hub connecting:
- ScreenshotManager (capture)
- SolutionProcessor (AI)
- HotkeyManager (keyboard shortcuts)
- TrayManager (system tray)
- OverlayWindow (UI)

Maps to: main.ts (AppState class).
"""

import logging
import sys
from typing import TYPE_CHECKING

from PyQt6.QtCore import QObject, pyqtSignal, QTimer

from core.screenshot_manager import ScreenshotManager
from core.hotkey_manager import HotkeyManager
from core.tray_manager import TrayManager
from processing.solution_processor import SolutionProcessor

if TYPE_CHECKING:
    from ui.overlay_window import OverlayWindow

logger = logging.getLogger(__name__)


class AppState(QObject):
    """
    Application singleton — coordinates all subsystems.

    Instantiated once in run.py. Holds references to all managers
    and the overlay window. Registers hotkeys and connects signals.

    Usage::

        app_state = AppState.get_instance()
        app_state.set_window(overlay_window)
        app_state.initialize()
    """

    # ── Singleton ──────────────────────────────────────────────────────
    _instance: "AppState | None" = None

    @classmethod
    def get_instance(cls) -> "AppState":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ── Init ───────────────────────────────────────────────────────────

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        self._view: str = "queue"  # "queue" | "solutions"
        self._problem_info: dict | None = None
        self._has_debugged: bool = False
        self._window: "OverlayWindow | None" = None

        # Subsystems
        self._screenshot_mgr = ScreenshotManager()
        self._hotkey_mgr = HotkeyManager()
        self._tray_mgr = TrayManager()
        self._processor = SolutionProcessor(self)

        # Connect processor signals to UI handlers
        self._processor.initial_start.connect(self._on_initial_start)
        self._processor.problem_extracted.connect(self._on_problem_extracted)
        self._processor.solution_success.connect(self._on_solution_success)
        self._processor.solution_error.connect(self._on_solution_error)
        self._processor.no_screenshots.connect(self._on_no_screenshots)
        self._processor.debug_start.connect(self._on_debug_start)
        self._processor.debug_success.connect(self._on_debug_success)
        self._processor.debug_error.connect(self._on_debug_error)

        logger.info("AppState initialized")

    # ------------------------------------------------------------------
    # Window Registration
    # ------------------------------------------------------------------

    def set_window(self, window: "OverlayWindow") -> None:
        """Register the overlay window and wire up UI callbacks."""
        self._window = window

        # Give the processor to the queue view for chat
        window.queue_view.set_processor(self._processor)

        # Wire window UI signals → app state handlers
        window.queue_view.screenshot_requested.connect(self.take_screenshot)
        window.queue_view.process_requested.connect(self.process_screenshots)
        window.queue_view.delete_screenshot.connect(self.delete_screenshot)
        window.queue_view.reset_requested.connect(self.reset)

        window.solution_view.back_to_queue.connect(self.reset)
        window.solution_view.debug_requested.connect(self._on_debug_btn_clicked)

        # Store reset callback in window
        window._on_reset = self.reset

        logger.info("Window registered with AppState")

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def initialize(self) -> None:
        """
        Register hotkeys and start tray.
        Call this after the window has been shown.
        """
        self._register_hotkeys()
        self._start_tray()

        # Apply screen capture protection after window is visible
        if self._window:
            QTimer.singleShot(500, self._apply_capture_protection)

        logger.info("AppState fully initialized")

    def _apply_capture_protection(self) -> None:
        """Apply Win32 screen-capture invisibility."""
        if self._window:
            success = self._window.apply_screen_capture_protection()
            if success:
                logger.info("Screen capture protection active")
            else:
                logger.warning(
                    "Screen capture protection not available on this platform"
                )

    # ------------------------------------------------------------------
    # Hotkey Registration
    # ------------------------------------------------------------------

    def _register_hotkeys(self) -> None:
        self._hotkey_mgr.register_all(
            on_screenshot=self._hotkey_screenshot,
            on_process=self.process_screenshots,
            on_toggle=self.toggle_window,
            on_reset=self.reset,
            on_move_left=self.move_window_left,
            on_move_right=self.move_window_right,
            on_move_up=self.move_window_up,
            on_move_down=self.move_window_down,
            on_center_show=self.center_and_show,
            on_quit=self.quit_app,
        )

    def _hotkey_screenshot(self) -> None:
        """Hotkey handler: Ctrl+H — runs on hotkey thread, marshals to Qt."""
        QTimer.singleShot(0, self.take_screenshot)

    # ------------------------------------------------------------------
    # Tray
    # ------------------------------------------------------------------

    def _start_tray(self) -> None:
        self._tray_mgr.start(
            on_show=self.center_and_show,
            on_toggle=self.toggle_window,
            on_screenshot=self.take_screenshot,
            on_quit=self.quit_app,
        )

    # ------------------------------------------------------------------
    # Core Actions
    # ------------------------------------------------------------------

    def take_screenshot(self) -> None:
        """
        Capture a screenshot (hides window first, shows after).
        Fires screenshot_taken signal to update UI.
        """
        if not self._window:
            return

        try:
            # Hide overlay so it's not in the screenshot
            was_visible = self._window.is_window_visible()
            self._window.hide_window()

            # Small delay for window to actually disappear
            QTimer.singleShot(120, lambda: self._do_screenshot(was_visible))

        except Exception as e:
            logger.error(f"Screenshot error: {e}")

    def _do_screenshot(self, restore_visibility: bool) -> None:
        """Perform the actual capture after the window is hidden."""
        try:
            path = self._screenshot_mgr.take_screenshot()
            preview = self._screenshot_mgr.get_image_preview(path)

            # Update UI
            screenshots = self._screenshot_mgr.get_all_previews()
            if self._window:
                self._window.update_screenshots(screenshots)

            # Auto-analyze via chat
            if self._window:
                self._analyze_screenshot_for_chat(path)

            logger.info(f"Screenshot captured: {path}")

        except Exception as e:
            logger.error(f"Screenshot failed: {e}")
            if self._window:
                self._window.queue_view.show_toast("Error", str(e), "error")
        finally:
            if restore_visibility and self._window:
                QTimer.singleShot(50, self._window.show_window)

    def _analyze_screenshot_for_chat(self, path: str) -> None:
        """Automatically analyze screenshot and show result in chat."""
        def _do():
            try:
                result = self._processor.llm_router.analyze_image(path)
                text = result.get("text", "")
                if text and self._window:
                    QTimer.singleShot(
                        0,
                        lambda: self._window.queue_view.add_ai_message(text)
                    )
            except Exception as e:
                logger.error(f"Auto-analysis error: {e}")

        from processing.solution_processor import WorkerThread
        thread = WorkerThread(_do)
        thread.start()
        self._auto_analysis_thread = thread  # keep reference

    def process_screenshots(self) -> None:
        """
        Send screenshots to AI for full analysis.
        Switches view to Solution and begins processing pipeline.
        """
        self._processor.process_screenshots(
            view=self._view,
            screenshot_queue=self._screenshot_mgr.screenshot_queue,
            extra_screenshot_queue=self._screenshot_mgr.extra_screenshot_queue,
            problem_info=self._problem_info,
        )

    def delete_screenshot(self, index: int) -> None:
        """Delete a screenshot from the active queue by index."""
        queue = (
            self._screenshot_mgr.screenshot_queue
            if self._view == "queue"
            else self._screenshot_mgr.extra_screenshot_queue
        )
        if 0 <= index < len(queue):
            path = queue[index]
            result = self._screenshot_mgr.delete_screenshot(path)
            if result.get("success"):
                screenshots = self._screenshot_mgr.get_all_previews()
                if self._window:
                    self._window.update_screenshots(screenshots)

    def reset(self) -> None:
        """Clear queues, reset view, cancel ongoing processing."""
        self._processor.cancel()
        self._screenshot_mgr.clear_queues()
        self._problem_info = None
        self._has_debugged = False
        self._view = "queue"
        self._screenshot_mgr.view = "queue"

        if self._window:
            self._window.reset_to_queue()

        logger.info("App state reset")

    # ------------------------------------------------------------------
    # Window Controls
    # ------------------------------------------------------------------

    def toggle_window(self) -> None:
        if self._window:
            QTimer.singleShot(0, self._window.toggle_visibility)

    def center_and_show(self) -> None:
        if self._window:
            QTimer.singleShot(0, self._window.center_and_show)

    def move_window_left(self) -> None:
        if self._window:
            QTimer.singleShot(0, self._window.move_left)

    def move_window_right(self) -> None:
        if self._window:
            QTimer.singleShot(0, self._window.move_right)

    def move_window_up(self) -> None:
        if self._window:
            QTimer.singleShot(0, self._window.move_up)

    def move_window_down(self) -> None:
        if self._window:
            QTimer.singleShot(0, self._window.move_down)

    # ------------------------------------------------------------------
    # Processing Event Handlers (connected to SolutionProcessor signals)
    # ------------------------------------------------------------------

    def _on_initial_start(self) -> None:
        self._view = "solutions"
        self._screenshot_mgr.view = "solutions"
        if self._window:
            self._window.show_loading()

    def _on_problem_extracted(self, problem_info: dict) -> None:
        self._problem_info = problem_info
        if self._window:
            self._window.show_problem(problem_info)

    def _on_solution_success(self, solution_data: dict) -> None:
        if self._window:
            self._window.show_solution(solution_data)

    def _on_solution_error(self, error: str) -> None:
        if self._window:
            self._window.show_error(error)

    def _on_no_screenshots(self) -> None:
        if self._window:
            self._window.show_no_screenshots_toast()

    def _on_debug_start(self) -> None:
        if self._window:
            self._window.solution_view.show_loading()

    def _on_debug_success(self, debug_data: dict) -> None:
        self._has_debugged = True
        if self._window:
            self._window.show_solution(debug_data)

    def _on_debug_error(self, error: str) -> None:
        if self._window:
            self._window.show_error(f"Debug error: {error}")

    def _on_debug_btn_clicked(self) -> None:
        """User clicked Debug — switch to debug mode."""
        self._view = "solutions"
        self._screenshot_mgr.view = "solutions"
        if self._window:
            self._window.solution_view.show_toast(
                "Debug mode",
                "Take a screenshot (Ctrl+H) then press Ctrl+Enter",
                "neutral",
            )

    # ------------------------------------------------------------------
    # App Lifecycle
    # ------------------------------------------------------------------

    def quit_app(self) -> None:
        """Clean up and quit."""
        logger.info("Quitting application…")
        self._hotkey_mgr.unregister_all()
        self._tray_mgr.stop()
        self._screenshot_mgr.close()

        from utils.file_utils import cleanup_temp_files
        cleanup_temp_files()

        from PyQt6.QtWidgets import QApplication
        QApplication.quit()
