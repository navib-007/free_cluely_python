"""
LLM Router — routes AI requests to the currently active provider.

Supports runtime switching between Gemini and Ollama without restarting.
"""

import logging

from ai.base_provider import BaseAIProvider
from ai.gemini_provider import GeminiProvider
from ai.ollama_provider import OllamaProvider
from config.settings import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    USE_OLLAMA,
    OLLAMA_MODEL,
    OLLAMA_URL,
)

logger = logging.getLogger(__name__)


class LLMRouter:
    """
    Routes all AI requests to the active provider.

    On construction, automatically initializes the correct provider
    based on the settings in ``.env``:
    - If ``USE_OLLAMA=true``: initializes OllamaProvider
    - Otherwise: initializes GeminiProvider with ``GEMINI_API_KEY``

    The active provider can be switched at runtime via
    ``switch_to_gemini()`` or ``switch_to_ollama()``.
    """

    def __init__(self) -> None:
        self._provider: BaseAIProvider | None = None

        if USE_OLLAMA:
            logger.info("Initializing with Ollama provider")
            self._provider = OllamaProvider(
                model=OLLAMA_MODEL,
                base_url=OLLAMA_URL,
            )
        elif GEMINI_API_KEY and GEMINI_API_KEY != "your_api_key_here":
            logger.info("Initializing with Gemini provider")
            self._provider = GeminiProvider(
                api_key=GEMINI_API_KEY,
                model_name=GEMINI_MODEL,
            )
        else:
            logger.warning(
                "No AI provider configured. Set GEMINI_API_KEY or USE_OLLAMA=true "
                "in your .env file."
            )

    # ------------------------------------------------------------------
    # Provider Access
    # ------------------------------------------------------------------

    @property
    def provider(self) -> BaseAIProvider:
        """Get the active AI provider. Raises if none configured."""
        if self._provider is None:
            raise RuntimeError(
                "No AI provider configured. Set GEMINI_API_KEY in .env "
                "or set USE_OLLAMA=true"
            )
        return self._provider

    def get_current_config(self) -> dict:
        """
        Get the current provider configuration.

        Returns
        -------
        dict
            ``{"provider": str, "model": str, "is_ollama": bool}``
        """
        if self._provider is None:
            return {"provider": "none", "model": "none", "is_ollama": False}

        return {
            "provider": self._provider.get_provider_name(),
            "model": self._provider.get_model_name(),
            "is_ollama": isinstance(self._provider, OllamaProvider),
        }

    # ------------------------------------------------------------------
    # Provider Switching
    # ------------------------------------------------------------------

    def switch_to_gemini(self, api_key: str | None = None) -> None:
        """
        Switch to the Gemini AI provider.

        Parameters
        ----------
        api_key : str, optional
            Gemini API key. Uses ``GEMINI_API_KEY`` from settings if not given.
        """
        key = api_key or GEMINI_API_KEY
        if not key:
            raise ValueError("No Gemini API key provided")

        self._provider = GeminiProvider(api_key=key)
        logger.info("Switched to Gemini provider")

    def switch_to_ollama(
        self,
        model: str | None = None,
        url: str | None = None,
    ) -> None:
        """
        Switch to the Ollama AI provider.

        Parameters
        ----------
        model : str, optional
            Ollama model name. Auto-detects if not given.
        url : str, optional
            Ollama API URL. Defaults to ``http://localhost:11434``.
        """
        self._provider = OllamaProvider(
            model=model or OLLAMA_MODEL,
            base_url=url or OLLAMA_URL,
        )
        logger.info(f"Switched to Ollama provider: {self._provider.get_model_name()}")

    # ------------------------------------------------------------------
    # Delegated Methods (forward to active provider)
    # ------------------------------------------------------------------

    def analyze_image(self, image_path: str) -> dict:
        """Analyze an image file."""
        return self.provider.analyze_image(image_path)

    def extract_problem_from_images(self, image_paths: list[str]) -> dict:
        """Extract problem info from images."""
        return self.provider.extract_problem_from_images(image_paths)

    def generate_solution(self, problem_info: dict) -> dict:
        """Generate a solution."""
        return self.provider.generate_solution(problem_info)

    def debug_with_images(
        self, problem_info: dict, current_code: str, image_paths: list[str]
    ) -> dict:
        """Debug with additional images."""
        return self.provider.debug_with_images(problem_info, current_code, image_paths)

    def chat(self, message: str) -> str:
        """Chat with the AI."""
        return self.provider.chat(message)

    def analyze_audio(self, audio_data: bytes, mime_type: str) -> dict:
        """Analyze audio data."""
        return self.provider.analyze_audio(audio_data, mime_type)

    def test_connection(self) -> tuple[bool, str | None]:
        """Test the current provider connection."""
        return self.provider.test_connection()

    def get_ollama_models(self) -> list[str]:
        """Get available Ollama models (only works if Ollama provider)."""
        if isinstance(self._provider, OllamaProvider):
            return self._provider.get_available_models()
        # Try creating a temp client to check
        try:
            temp = OllamaProvider(base_url=OLLAMA_URL)
            models = temp.get_available_models()
            temp.close()
            return models
        except Exception:
            return []
