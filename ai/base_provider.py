"""
Abstract base class for AI providers.

All AI providers (Gemini, Ollama, future providers) must implement
this interface so the app can switch between them seamlessly.
"""

from abc import ABC, abstractmethod


class BaseAIProvider(ABC):
    """
    Abstract interface for AI / LLM providers.

    Any new provider (OpenAI, Claude, etc.) should subclass this
    and implement all methods.
    """

    @abstractmethod
    def analyze_image(self, image_path: str) -> dict:
        """
        Analyze an image file and return a natural-language description.

        Parameters
        ----------
        image_path : str
            Path to the image file on disk.

        Returns
        -------
        dict
            ``{"text": str, "timestamp": int}``
        """
        ...

    @abstractmethod
    def extract_problem_from_images(self, image_paths: list[str]) -> dict:
        """
        Extract structured problem info from one or more images.

        Parameters
        ----------
        image_paths : list[str]
            List of image file paths.

        Returns
        -------
        dict
            Structured problem data with keys like ``problem_statement``,
            ``context``, ``suggested_responses``, ``reasoning``.
        """
        ...

    @abstractmethod
    def generate_solution(self, problem_info: dict) -> dict:
        """
        Generate a solution for a given problem.

        Parameters
        ----------
        problem_info : dict
            Problem info as returned by ``extract_problem_from_images``.

        Returns
        -------
        dict
            ``{"solution": {"code": str, "problem_statement": str, ...}}``
        """
        ...

    @abstractmethod
    def debug_with_images(
        self, problem_info: dict, current_code: str, image_paths: list[str]
    ) -> dict:
        """
        Debug a solution using additional screenshot context.

        Parameters
        ----------
        problem_info : dict
            The original problem info.
        current_code : str
            The current solution code to debug.
        image_paths : list[str]
            Paths to debug screenshots.

        Returns
        -------
        dict
            Updated solution with debug feedback.
        """
        ...

    @abstractmethod
    def chat(self, message: str) -> str:
        """
        Send a chat message and get a response.

        Parameters
        ----------
        message : str
            The user's message.

        Returns
        -------
        str
            The AI's response text.
        """
        ...

    @abstractmethod
    def analyze_audio(self, audio_data: bytes, mime_type: str) -> dict:
        """
        Analyze audio data and return a transcription/analysis.

        Parameters
        ----------
        audio_data : bytes
            Raw audio data (base64-decoded).
        mime_type : str
            MIME type (e.g., ``audio/mp3``, ``audio/webm``).

        Returns
        -------
        dict
            ``{"text": str, "timestamp": int}``
        """
        ...

    @abstractmethod
    def test_connection(self) -> tuple[bool, str | None]:
        """
        Test if the AI provider is reachable and working.

        Returns
        -------
        tuple[bool, str | None]
            ``(True, None)`` on success, ``(False, error_message)`` on failure.
        """
        ...

    @abstractmethod
    def get_provider_name(self) -> str:
        """Return the provider name (e.g., 'gemini', 'ollama')."""
        ...

    @abstractmethod
    def get_model_name(self) -> str:
        """Return the current model name."""
        ...
