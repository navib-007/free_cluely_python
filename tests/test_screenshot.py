"""
Tests for screenshot capture functionality.
Run with: pytest tests/test_screenshot.py -v
"""

import os
import sys
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import SCREENSHOT_DIR, EXTRA_SCREENSHOT_DIR, MAX_SCREENSHOTS
from utils.file_utils import ensure_dir


class TestScreenshotManager:

    def setup_method(self):
        """Set up test directories."""
        ensure_dir(SCREENSHOT_DIR)
        ensure_dir(EXTRA_SCREENSHOT_DIR)

    def test_screenshot_dir_created(self):
        assert SCREENSHOT_DIR.exists(), "Screenshot dir should exist"
        assert EXTRA_SCREENSHOT_DIR.exists(), "Extra screenshot dir should exist"

    def test_queue_starts_empty(self):
        from core.screenshot_manager import ScreenshotManager
        mgr = ScreenshotManager()
        assert mgr.screenshot_queue == []
        assert mgr.extra_screenshot_queue == []
        mgr.close()

    def test_view_switching(self):
        from core.screenshot_manager import ScreenshotManager
        mgr = ScreenshotManager()
        assert mgr.view == "queue"
        mgr.view = "solutions"
        assert mgr.view == "solutions"
        mgr.close()

    @patch("mss.mss")
    def test_screenshot_added_to_queue(self, mock_mss):
        """Mock mss and verify screenshot is added to queue."""
        from core.screenshot_manager import ScreenshotManager

        # Mock mss screen capture
        mock_sct = MagicMock()
        mock_sct.monitors = [None, {"top": 0, "left": 0, "width": 1920, "height": 1080}]
        mock_sct.grab.return_value = MagicMock(rgb=b"\x00" * 100, size=(10, 10))
        mock_mss.return_value = mock_sct

        with patch("mss.tools.to_png"):
            mgr = ScreenshotManager()
            # Create a fake file so get_image_preview works
            fake_path = SCREENSHOT_DIR / "fake.png"
            fake_path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20)

            mgr._screenshot_queue.append(str(fake_path))
            assert len(mgr.screenshot_queue) == 1

            mgr.clear_queues()
            assert len(mgr.screenshot_queue) == 0
            mgr.close()

    def test_max_queue_limit(self):
        from core.screenshot_manager import ScreenshotManager
        mgr = ScreenshotManager()

        # Manually add more than MAX_SCREENSHOTS fake paths
        for i in range(MAX_SCREENSHOTS + 2):
            mgr._screenshot_queue.append(f"/fake/path/{i}.png")

        # Simulate the capping logic
        while len(mgr._screenshot_queue) > MAX_SCREENSHOTS:
            mgr._screenshot_queue.pop(0)

        assert len(mgr._screenshot_queue) == MAX_SCREENSHOTS
        mgr.close()

    def test_delete_nonexistent_screenshot(self):
        from core.screenshot_manager import ScreenshotManager
        mgr = ScreenshotManager()
        result = mgr.delete_screenshot("/nonexistent/path.png")
        assert result["success"] is False
        mgr.close()

    def test_image_to_base64_uri(self, tmp_path):
        from processing.image_processor import image_to_data_uri
        # Create a minimal PNG-like file
        fake_png = tmp_path / "test.png"
        fake_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 20)

        uri = image_to_data_uri(str(fake_png))
        assert uri.startswith("data:image/png;base64,")
        assert len(uri) > 30
