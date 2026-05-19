"""
Audio recording and processing.

Records microphone audio using ``sounddevice`` and converts it
to a format suitable for AI analysis.
"""

import base64
import io
import logging
import tempfile
from pathlib import Path

import numpy as np

from config.settings import AUDIO_SAMPLE_RATE, AUDIO_CHANNELS, AUDIO_RECORD_DURATION

logger = logging.getLogger(__name__)


def record_audio(
    duration: int | None = None,
    sample_rate: int | None = None,
) -> tuple[bytes, str]:
    """
    Record audio from the default microphone.

    Parameters
    ----------
    duration : int, optional
        Recording duration in seconds. Defaults to ``AUDIO_RECORD_DURATION``.
    sample_rate : int, optional
        Sample rate in Hz. Defaults to ``AUDIO_SAMPLE_RATE``.

    Returns
    -------
    tuple[bytes, str]
        (raw_wav_bytes, mime_type)
    """
    import sounddevice as sd
    import soundfile as sf

    dur = duration or AUDIO_RECORD_DURATION
    sr = sample_rate or AUDIO_SAMPLE_RATE

    logger.info(f"Recording audio: {dur}s at {sr}Hz...")

    try:
        # Record audio
        recording = sd.rec(
            int(dur * sr),
            samplerate=sr,
            channels=AUDIO_CHANNELS,
            dtype="float32",
        )
        sd.wait()  # Block until recording is complete

        # Convert to WAV bytes in memory
        buffer = io.BytesIO()
        sf.write(buffer, recording, sr, format="WAV")
        wav_bytes = buffer.getvalue()

        logger.info(f"Audio recorded: {len(wav_bytes)} bytes")
        return wav_bytes, "audio/wav"

    except Exception as e:
        logger.error(f"Audio recording failed: {e}")
        raise


def audio_to_base64(audio_bytes: bytes) -> str:
    """
    Convert audio bytes to base64 string.

    Parameters
    ----------
    audio_bytes : bytes
        Raw audio data.

    Returns
    -------
    str
        Base64-encoded string.
    """
    return base64.b64encode(audio_bytes).decode("utf-8")


def audio_file_to_base64(filepath: str) -> tuple[str, str]:
    """
    Read an audio file and return base64 data and MIME type.

    Parameters
    ----------
    filepath : str
        Path to the audio file.

    Returns
    -------
    tuple[str, str]
        (base64_data, mime_type)
    """
    p = Path(filepath)
    data = p.read_bytes()
    b64 = base64.b64encode(data).decode("utf-8")

    # Determine MIME type from extension
    ext = p.suffix.lower()
    mime_map = {
        ".mp3": "audio/mp3",
        ".wav": "audio/wav",
        ".webm": "audio/webm",
        ".ogg": "audio/ogg",
        ".m4a": "audio/m4a",
        ".flac": "audio/flac",
    }
    mime_type = mime_map.get(ext, "audio/wav")

    return b64, mime_type


def save_audio_temp(audio_bytes: bytes, extension: str = ".wav") -> str:
    """
    Save audio bytes to a temporary file.

    Parameters
    ----------
    audio_bytes : bytes
        Raw audio data.
    extension : str
        File extension (e.g., ".wav", ".mp3").

    Returns
    -------
    str
        Path to the temporary file.
    """
    with tempfile.NamedTemporaryFile(
        suffix=extension, delete=False, prefix="cluely_audio_"
    ) as f:
        f.write(audio_bytes)
        return f.name
