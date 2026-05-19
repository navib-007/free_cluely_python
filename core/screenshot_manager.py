"""
Screenshot capture and queue management.

Uses the ``mss`` library for fast screen capture (~30-50ms per frame).
Manages two queues: primary (for initial analysis) and extra (for debugging).
"""

import base64
import logging
import uuid
from pathlib import Path

import mss
import mss.tools
from PIL import Image

from config.settings import (
    MAX_SCREENSHOTS,
    SCREENSHOT_DIR,
    EXTRA_SCREENSHOT_DIR,
)
from utils.file_utils import ensure_dir, safe_delete_file

logger = logging.getLogger(__name__)


class ScreenshotManager:
    """
    Captures screenshots and manages two queues.

    The *primary queue* holds screenshots taken in "queue" view (for initial
    problem extraction).  The *extra queue* holds screenshots taken in
    "solutions" view (for debugging / follow-up analysis).

    Each queue is capped at ``MAX_SCREENSHOTS``.  When the cap is exceeded the
    oldest screenshot is automatically deleted from disk and removed from the
    queue.
    """

    def __init__(self) -> None:
        self._screenshot_queue: list[str] = []
        self._extra_screenshot_queue: list[str] = []
        self._view: str = "queue"  # "queue" | "solutions"

        # Ensure directories exist
        ensure_dir(SCREENSHOT_DIR)
        ensure_dir(EXTRA_SCREENSHOT_DIR)

        # Pre-create the mss instance (reusable for speed)
        self._sct = mss.mss()

        logger.info("ScreenshotManager initialized")

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def view(self) -> str:
        return self._view

    @view.setter
    def view(self, value: str) -> None:
        self._view = value

    @property
    def screenshot_queue(self) -> list[str]:
        """Return a copy of the primary screenshot queue."""
        return list(self._screenshot_queue)

    @property
    def extra_screenshot_queue(self) -> list[str]:
        """Return a copy of the extra screenshot queue."""
        return list(self._extra_screenshot_queue)

    # ------------------------------------------------------------------
    # Core Methods
    # ------------------------------------------------------------------

    def take_screenshot(self) -> str:
        """
        Capture a full-screen screenshot and add it to the active queue.

        Returns
        -------
        str
            Absolute path to the saved screenshot PNG file.

        Raises
        ------
        RuntimeError
            If screenshot capture fails.
        """
        try:
            filename = f"{uuid.uuid4()}.png"

            if self._view == "queue":
                save_dir = SCREENSHOT_DIR
                queue = self._screenshot_queue
            else:
                save_dir = EXTRA_SCREENSHOT_DIR
                queue = self._extra_screenshot_queue

            filepath = str(save_dir / filename)

            # Capture the primary monitor (index 1 in mss = primary screen)
            monitor = self._sct.monitors[1]  # Primary monitor
            sct_img = self._sct.grab(monitor)

            # Save to PNG file
            mss.tools.to_png(sct_img.rgb, sct_img.size, output=filepath)

            # Add to queue
            queue.append(filepath)

            # Enforce max queue size
            if len(queue) > MAX_SCREENSHOTS:
                removed_path = queue.pop(0)
                safe_delete_file(removed_path)
                logger.debug(f"Removed oldest screenshot: {removed_path}")

            logger.info(f"Screenshot saved: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Screenshot capture failed: {e}")
            raise RuntimeError(f"Failed to take screenshot: {e}") from e

    def get_image_preview(self, filepath: str) -> str:
        """
        Read a screenshot file and return it as a base64 data URI.

        Parameters
        ----------
        filepath : str
            Path to the image file.

        Returns
        -------
        str
            Base64 data URI string (``data:image/png;base64,...``).
        """
        try:
            with open(filepath, "rb") as f:
                data = f.read()
            b64 = base64.b64encode(data).decode("utf-8")
            return f"data:image/png;base64,{b64}"
        except Exception as e:
            logger.error(f"Error reading image preview: {e}")
            raise

    def get_image_base64(self, filepath: str) -> str:
        """
        Read a screenshot file and return raw base64 string (no URI prefix).

        Parameters
        ----------
        filepath : str
            Path to the image file.

        Returns
        -------
        str
            Raw base64-encoded string.
        """
        with open(filepath, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def delete_screenshot(self, filepath: str) -> dict:
        """
        Delete a screenshot from disk and remove it from the active queue.

        Parameters
        ----------
        filepath : str
            Path to the screenshot to delete.

        Returns
        -------
        dict
            ``{"success": True}`` or ``{"success": False, "error": "..."}``
        """
        try:
            deleted = safe_delete_file(filepath)
            if not deleted:
                return {"success": False, "error": "File not found"}

            # Remove from the correct queue
            if filepath in self._screenshot_queue:
                self._screenshot_queue.remove(filepath)
            elif filepath in self._extra_screenshot_queue:
                self._extra_screenshot_queue.remove(filepath)

            return {"success": True}

        except Exception as e:
            logger.error(f"Error deleting screenshot: {e}")
            return {"success": False, "error": str(e)}

    def clear_queues(self) -> None:
        """Delete all screenshot files and empty both queues."""
        for path in self._screenshot_queue:
            safe_delete_file(path)
        self._screenshot_queue.clear()

        for path in self._extra_screenshot_queue:
            safe_delete_file(path)
        self._extra_screenshot_queue.clear()

        logger.info("All screenshot queues cleared")

    def get_all_previews(self) -> list[dict]:
        """
        Get preview data for all screenshots in the active queue.

        Returns
        -------
        list[dict]
            List of ``{"path": str, "preview": str}`` dicts.
        """
        queue = (
            self._screenshot_queue
            if self._view == "queue"
            else self._extra_screenshot_queue
        )
        previews = []
        for path in queue:
            try:
                preview = self.get_image_preview(path)
                previews.append({"path": path, "preview": preview})
            except Exception as e:
                logger.error(f"Failed to preview {path}: {e}")
        return previews

    def close(self) -> None:
        """Release the mss screen capture instance."""
        try:
            self._sct.close()
        except Exception:
            pass
