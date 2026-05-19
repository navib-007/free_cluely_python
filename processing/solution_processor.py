"""
Solution processor — orchestrates the screenshot → AI → solution pipeline.

This is the brain that ties screenshot capture and AI analysis together.
Maps directly to the original ProcessingHelper.ts.
"""

import logging

from PyQt6.QtCore import QObject, pyqtSignal, QThread

from ai.llm_router import LLMRouter

logger = logging.getLogger(__name__)


class SolutionProcessor(QObject):
    """
    Orchestrates the flow of:
    1. Taking screenshots
    2. Sending them to AI for analysis
    3. Returning solutions / debug feedback to the UI

    All heavy AI calls run on a background QThread to keep the UI responsive.

    Signals
    -------
    initial_start : emitted when processing begins
    problem_extracted(dict) : emitted when problem info is ready
    solution_success(dict) : emitted when solution is generated
    solution_error(str) : emitted on error
    no_screenshots : emitted when there are no screenshots to process
    debug_start : emitted when debug processing begins
    debug_success(dict) : emitted when debug result is ready
    debug_error(str) : emitted on debug error
    """

    # Signals for UI communication (replaces Electron IPC events)
    initial_start = pyqtSignal()
    problem_extracted = pyqtSignal(dict)
    solution_success = pyqtSignal(dict)
    solution_error = pyqtSignal(str)
    no_screenshots = pyqtSignal()
    debug_start = pyqtSignal()
    debug_success = pyqtSignal(dict)
    debug_error = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._llm_router = LLMRouter()
        self._worker_thread: QThread | None = None
        logger.info("SolutionProcessor initialized")

    @property
    def llm_router(self) -> LLMRouter:
        """Access the LLM router for direct AI calls (e.g., chat)."""
        return self._llm_router

    # ------------------------------------------------------------------
    # Main Processing
    # ------------------------------------------------------------------

    def process_screenshots(
        self,
        view: str,
        screenshot_queue: list[str],
        extra_screenshot_queue: list[str],
        problem_info: dict | None,
    ) -> None:
        """
        Process screenshots based on the current view.

        In ``"queue"`` mode:
        - Analyzes the last screenshot with AI
        - Emits ``problem_extracted`` with the result

        In ``"solutions"`` mode (debug):
        - Takes extra screenshots + original problem info
        - Generates a debug solution
        - Emits ``debug_success`` with the result

        All processing happens on a background thread.

        Parameters
        ----------
        view : str
            Current view ("queue" or "solutions").
        screenshot_queue : list[str]
            Primary screenshot queue (paths).
        extra_screenshot_queue : list[str]
            Extra screenshot queue for debugging.
        problem_info : dict or None
            Previously extracted problem info (for debug mode).
        """
        if view == "queue":
            self._process_initial(screenshot_queue)
        else:
            self._process_debug(extra_screenshot_queue, problem_info)

    def _process_initial(self, screenshot_queue: list[str]) -> None:
        """Process screenshots for initial problem extraction."""
        if not screenshot_queue:
            self.no_screenshots.emit()
            return

        self.initial_start.emit()

        last_path = screenshot_queue[-1]

        # Check if it's an audio file
        if last_path.endswith((".mp3", ".wav", ".webm")):
            self._run_in_thread(self._do_audio_analysis, last_path)
        else:
            self._run_in_thread(self._do_image_analysis, last_path)

    def _process_debug(
        self, extra_queue: list[str], problem_info: dict | None
    ) -> None:
        """Process extra screenshots for debugging."""
        if not extra_queue:
            self.no_screenshots.emit()
            return

        if not problem_info:
            self.debug_error.emit("No problem info available")
            return

        self.debug_start.emit()
        self._run_in_thread(
            self._do_debug_analysis, problem_info, extra_queue
        )

    # ------------------------------------------------------------------
    # Background Workers
    # ------------------------------------------------------------------

    def _run_in_thread(self, fn, *args) -> None:
        """Run a function in a background QThread."""
        self._worker_thread = WorkerThread(fn, *args)
        self._worker_thread.start()

    def _do_image_analysis(self, image_path: str) -> None:
        """Analyze a screenshot image (runs in background thread)."""
        try:
            result = self._llm_router.analyze_image(image_path)

            problem_info = {
                "problem_statement": result.get("text", ""),
                "input_format": {
                    "description": "Generated from screenshot",
                    "parameters": [],
                },
                "output_format": {
                    "description": "Generated from screenshot",
                    "type": "string",
                    "subtype": "text",
                },
                "complexity": {"time": "N/A", "space": "N/A"},
                "test_cases": [],
                "validation_type": "manual",
                "difficulty": "custom",
            }

            self.problem_extracted.emit(problem_info)

        except Exception as e:
            logger.error(f"Image analysis error: {e}")
            self.solution_error.emit(str(e))

    def _do_audio_analysis(self, audio_path: str) -> None:
        """Analyze an audio file (runs in background thread)."""
        try:
            from processing.audio_processor import audio_file_to_base64

            b64_data, mime_type = audio_file_to_base64(audio_path)
            audio_bytes = __import__("base64").b64decode(b64_data)

            result = self._llm_router.analyze_audio(audio_bytes, mime_type)

            problem_info = {
                "problem_statement": result.get("text", ""),
                "input_format": {},
                "output_format": {},
                "constraints": [],
                "test_cases": [],
            }

            self.problem_extracted.emit(problem_info)

        except Exception as e:
            logger.error(f"Audio analysis error: {e}")
            self.solution_error.emit(str(e))

    def _do_debug_analysis(
        self, problem_info: dict, extra_queue: list[str]
    ) -> None:
        """Debug analysis with extra screenshots (runs in background)."""
        try:
            # Generate current solution first
            current_solution = self._llm_router.generate_solution(problem_info)
            current_code = current_solution.get("solution", {}).get("code", "")

            # Debug with extra screenshots
            debug_result = self._llm_router.debug_with_images(
                problem_info, current_code, extra_queue
            )

            self.debug_success.emit(debug_result)

        except Exception as e:
            logger.error(f"Debug analysis error: {e}")
            self.debug_error.emit(str(e))

    # ------------------------------------------------------------------
    # Direct AI Access
    # ------------------------------------------------------------------

    def chat(self, message: str) -> str:
        """
        Send a chat message to the AI (synchronous, for use from threads).

        Parameters
        ----------
        message : str
            The user's message.

        Returns
        -------
        str
            The AI's response.
        """
        return self._llm_router.chat(message)

    def cancel(self) -> None:
        """Cancel any ongoing processing."""
        if self._worker_thread and self._worker_thread.isRunning():
            self._worker_thread.terminate()
            self._worker_thread = None
            logger.info("Processing cancelled")


class WorkerThread(QThread):
    """
    Simple QThread wrapper that runs a callable in the background.

    Usage::

        thread = WorkerThread(my_function, arg1, arg2)
        thread.start()
    """

    def __init__(self, fn, *args, parent=None):
        super().__init__(parent)
        self._fn = fn
        self._args = args

    def run(self):
        try:
            self._fn(*self._args)
        except Exception as e:
            logger.error(f"WorkerThread error: {e}")
