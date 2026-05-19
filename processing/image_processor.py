"""
Image processing utilities.

Handles image → base64 conversion, preview generation,
and optional preprocessing (resize for faster AI processing).
"""

import base64
import logging
from pathlib import Path

from PIL import Image

logger = logging.getLogger(__name__)

# Max dimensions for images sent to AI (resize if larger for speed)
_MAX_AI_WIDTH = 1920
_MAX_AI_HEIGHT = 1080


def image_to_base64(filepath: str) -> str:
    """
    Read an image file and return its base64-encoded string.

    Parameters
    ----------
    filepath : str
        Path to the image file.

    Returns
    -------
    str
        Base64-encoded string of the image data.
    """
    data = Path(filepath).read_bytes()
    return base64.b64encode(data).decode("utf-8")


def image_to_data_uri(filepath: str) -> str:
    """
    Read an image file and return a base64 data URI.

    Returns
    -------
    str
        ``data:image/png;base64,...``
    """
    b64 = image_to_base64(filepath)
    return f"data:image/png;base64,{b64}"


def resize_for_ai(filepath: str, output_path: str | None = None) -> str:
    """
    Resize an image to optimal dimensions for AI processing.

    Large screenshots (e.g. 4K) are resized down to 1920x1080
    to reduce API payload size and improve response time.

    Parameters
    ----------
    filepath : str
        Path to the source image.
    output_path : str, optional
        Where to save the resized image. If None, overwrites the original.

    Returns
    -------
    str
        Path to the (potentially resized) image.
    """
    save_to = output_path or filepath

    try:
        with Image.open(filepath) as img:
            w, h = img.size

            if w <= _MAX_AI_WIDTH and h <= _MAX_AI_HEIGHT:
                # No resize needed
                if output_path and output_path != filepath:
                    img.save(save_to)
                return save_to

            # Calculate new size preserving aspect ratio
            ratio = min(_MAX_AI_WIDTH / w, _MAX_AI_HEIGHT / h)
            new_w = int(w * ratio)
            new_h = int(h * ratio)

            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            resized.save(save_to, "PNG", optimize=True)

            logger.debug(
                f"Resized image {w}x{h} → {new_w}x{new_h}: {save_to}"
            )
            return save_to

    except Exception as e:
        logger.error(f"Error resizing image: {e}")
        return filepath  # Return original on failure


def get_image_dimensions(filepath: str) -> tuple[int, int]:
    """
    Get image width and height.

    Returns
    -------
    tuple[int, int]
        (width, height)
    """
    with Image.open(filepath) as img:
        return img.size
