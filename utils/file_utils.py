"""
File system utilities for managing temp dirs and screenshot storage.
"""

import os
import shutil
import logging
from pathlib import Path

from config.settings import SCREENSHOT_DIR, EXTRA_SCREENSHOT_DIR

logger = logging.getLogger(__name__)


def ensure_dir(directory: Path) -> Path:
    """
    Create a directory (and parents) if it doesn't exist.

    Parameters
    ----------
    directory : Path
        The directory path to create.

    Returns
    -------
    Path
        The same directory path (for chaining).
    """
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def init_screenshot_dirs() -> tuple[Path, Path]:
    """
    Create the screenshot and extra-screenshot directories.

    Returns
    -------
    tuple[Path, Path]
        (screenshot_dir, extra_screenshot_dir)
    """
    s_dir = ensure_dir(SCREENSHOT_DIR)
    e_dir = ensure_dir(EXTRA_SCREENSHOT_DIR)
    logger.info(f"Screenshot dirs ready: {s_dir}, {e_dir}")
    return s_dir, e_dir


def cleanup_temp_files() -> None:
    """
    Delete all temporary screenshot files and directories.
    Called on application shutdown.
    """
    for d in (SCREENSHOT_DIR, EXTRA_SCREENSHOT_DIR):
        if d.exists():
            try:
                shutil.rmtree(d)
                logger.info(f"Cleaned up temp directory: {d}")
            except Exception as e:
                logger.error(f"Failed to clean up {d}: {e}")


def safe_delete_file(filepath: str | Path) -> bool:
    """
    Safely delete a file if it exists.

    Parameters
    ----------
    filepath : str | Path
        Path to the file to delete.

    Returns
    -------
    bool
        True if file was deleted, False if it didn't exist or error.
    """
    p = Path(filepath)
    if not p.exists():
        logger.warning(f"File does not exist: {p}")
        return False
    try:
        p.unlink()
        logger.debug(f"Deleted file: {p}")
        return True
    except Exception as e:
        logger.error(f"Error deleting {p}: {e}")
        return False


def get_file_size_mb(filepath: str | Path) -> float:
    """Get file size in megabytes."""
    p = Path(filepath)
    if p.exists():
        return p.stat().st_size / (1024 * 1024)
    return 0.0
