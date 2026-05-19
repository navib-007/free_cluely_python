"""
Configuration & Settings for Free Cluely Python.

Loads environment variables from .env file and provides
centralized access to all application constants.
"""

import os
import sys
import tempfile
from pathlib import Path
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Load .env from project root (one level up from config/)
# ---------------------------------------------------------------------------
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"

if _ENV_FILE.exists():
    load_dotenv(_ENV_FILE)
else:
    # Also try current working directory
    _cwd_env = Path.cwd() / ".env"
    if _cwd_env.exists():
        load_dotenv(_cwd_env)

# ---------------------------------------------------------------------------
# AI Provider Settings
# ---------------------------------------------------------------------------
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
USE_OLLAMA: bool = os.getenv("USE_OLLAMA", "false").lower() == "true"
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2")
OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434")

# Gemini model to use (gemini-2.0-flash is fastest)
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# ---------------------------------------------------------------------------
# Application Constants
# ---------------------------------------------------------------------------
APP_NAME: str = "Free Cluely"
APP_VERSION: str = "1.0.0"

# Max screenshots in each queue
MAX_SCREENSHOTS: int = 5

# Screenshot directories (inside temp folder for auto-cleanup)
_TEMP_BASE = Path(tempfile.gettempdir()) / "free_cluely"
SCREENSHOT_DIR: Path = _TEMP_BASE / "screenshots"
EXTRA_SCREENSHOT_DIR: Path = _TEMP_BASE / "extra_screenshots"

# ---------------------------------------------------------------------------
# Window Settings
# ---------------------------------------------------------------------------
WINDOW_DEFAULT_WIDTH: int = 420
WINDOW_DEFAULT_HEIGHT: int = 620
WINDOW_MIN_WIDTH: int = 300
WINDOW_MIN_HEIGHT: int = 200
WINDOW_START_X: int = 100
WINDOW_START_Y: int = 100
WINDOW_MOVE_STEP: int = 60  # Pixels to move per arrow key press
WINDOW_OPACITY: float = 0.95  # 0.0 = fully transparent, 1.0 = opaque

# ---------------------------------------------------------------------------
# Audio Settings
# ---------------------------------------------------------------------------
AUDIO_SAMPLE_RATE: int = 44100
AUDIO_CHANNELS: int = 1
AUDIO_RECORD_DURATION: int = 5  # seconds

# ---------------------------------------------------------------------------
# System Prompt for AI
# ---------------------------------------------------------------------------
SYSTEM_PROMPT: str = (
    "You are Wingman AI, a helpful, proactive assistant for any kind of "
    "problem or situation (not just coding). For any user input, analyze "
    "the situation, provide a clear problem statement, relevant context, "
    "and suggest several possible responses or actions the user could take "
    "next. Always explain your reasoning. Present your suggestions as a "
    "list of options or next steps."
)

# ---------------------------------------------------------------------------
# Platform Detection
# ---------------------------------------------------------------------------
IS_WINDOWS: bool = sys.platform == "win32"
IS_MACOS: bool = sys.platform == "darwin"
IS_LINUX: bool = sys.platform.startswith("linux")

# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def validate_config() -> list[str]:
    """
    Validate the configuration and return a list of warnings/errors.
    Returns an empty list if everything is OK.
    """
    issues: list[str] = []

    if not USE_OLLAMA and not GEMINI_API_KEY:
        issues.append(
            "No AI provider configured. Set GEMINI_API_KEY in .env "
            "or set USE_OLLAMA=true to use local Ollama."
        )

    if not USE_OLLAMA and GEMINI_API_KEY == "your_api_key_here":
        issues.append(
            "GEMINI_API_KEY is still the placeholder value. "
            "Get a real key from https://makersuite.google.com/app/apikey"
        )

    if not IS_WINDOWS:
        issues.append(
            f"Running on {sys.platform}. Screen-share invisibility "
            f"(SetWindowDisplayAffinity) only works on Windows 10 2004+."
        )

    return issues
