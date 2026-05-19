"""
Ollama (local LLM) provider.

Communicates with a locally-running Ollama instance via its HTTP API.
Supports model auto-detection and fallback.
"""

import json
import logging
import time

import httpx

from ai.base_provider import BaseAIProvider
from config.settings import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

# Default timeout for Ollama requests (local models can be slow)
_TIMEOUT = httpx.Timeout(120.0, connect=10.0)


class OllamaProvider(BaseAIProvider):
    """
    Ollama local LLM provider.

    Parameters
    ----------
    model : str, optional
        Model name (e.g., "llama3.2", "codellama"). If the model is not
        available, the provider will auto-select the first available model.
    base_url : str, optional
        Ollama API base URL. Defaults to ``http://localhost:11434``.
    """

    def __init__(
        self,
        model: str = "llama3.2",
        base_url: str = "http://localhost:11434",
    ) -> None:
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._client = httpx.Client(timeout=_TIMEOUT)

        logger.info(
            f"OllamaProvider initialized: model={self._model}, "
            f"url={self._base_url}"
        )

        # Auto-detect model on init
        self._initialize_model()

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _initialize_model(self) -> None:
        """Auto-detect and validate the selected model."""
        try:
            available = self.get_available_models()
            if not available:
                logger.warning("No Ollama models found. Pull a model first.")
                return

            if self._model not in available:
                old = self._model
                self._model = available[0]
                logger.info(
                    f"Model '{old}' not found. Auto-selected: {self._model}"
                )
        except Exception as e:
            logger.error(f"Failed to initialize Ollama model: {e}")

    def _generate(self, prompt: str) -> str:
        """
        Call the Ollama /api/generate endpoint.

        Parameters
        ----------
        prompt : str
            The prompt to send to the model.

        Returns
        -------
        str
            The model's response text.
        """
        try:
            resp = self._client.post(
                f"{self._base_url}/api/generate",
                json={
                    "model": self._model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                    },
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("response", "")

        except httpx.ConnectError:
            raise ConnectionError(
                f"Cannot connect to Ollama at {self._base_url}. "
                f"Make sure Ollama is running: ollama serve"
            )
        except Exception as e:
            logger.error(f"Ollama generate error: {e}")
            raise

    @staticmethod
    def _clean_json_response(text: str) -> str:
        """Remove markdown code block wrappers from JSON responses."""
        import re
        text = re.sub(r"^```(?:json)?\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
        return text.strip()

    # ------------------------------------------------------------------
    # Public Helpers
    # ------------------------------------------------------------------

    def get_available_models(self) -> list[str]:
        """
        Fetch the list of locally available Ollama models.

        Returns
        -------
        list[str]
            List of model names (e.g., ["llama3.2:latest", "codellama:latest"]).
        """
        try:
            resp = self._client.get(f"{self._base_url}/api/tags")
            resp.raise_for_status()
            data = resp.json()
            models = [m["name"] for m in data.get("models", [])]
            return models
        except Exception as e:
            logger.error(f"Error fetching Ollama models: {e}")
            return []

    def switch_model(self, model: str) -> None:
        """Switch to a different Ollama model."""
        self._model = model
        logger.info(f"Switched Ollama model to: {model}")

    # ------------------------------------------------------------------
    # BaseAIProvider Implementation
    # ------------------------------------------------------------------

    def analyze_image(self, image_path: str) -> dict:
        """
        Analyze an image. Note: basic Ollama models don't support vision.
        For vision, use a multimodal model like llava.
        Falls back to OCR-based text description.
        """
        try:
            # Read image and convert to base64
            import base64
            from pathlib import Path

            img_data = Path(image_path).read_bytes()
            b64 = base64.b64encode(img_data).decode("utf-8")

            # Try vision-capable API (llava, bakllava, etc.)
            try:
                resp = self._client.post(
                    f"{self._base_url}/api/generate",
                    json={
                        "model": self._model,
                        "prompt": (
                            "Describe the content of this image concisely. "
                            "Suggest actions the user could take."
                        ),
                        "images": [b64],
                        "stream": False,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = data.get("response", "Image analysis not available")
            except Exception:
                # Fallback: just describe that we received an image
                text = self._generate(
                    f"{SYSTEM_PROMPT}\n\n"
                    "The user has taken a screenshot. Since I can't see images "
                    "directly, please provide general guidance on how to help "
                    "analyze visual content. Ask the user to describe what they see."
                )

            return {"text": text, "timestamp": int(time.time() * 1000)}

        except Exception as e:
            logger.error(f"Error analyzing image with Ollama: {e}")
            raise

    def extract_problem_from_images(self, image_paths: list[str]) -> dict:
        """Extract problem info. Limited vision support depends on model."""
        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            "The user has provided screenshots of a problem. "
            "Since you may not be able to see them directly, provide "
            "a template response asking the user to describe the problem.\n"
            "Return JSON: {\"problem_statement\": \"...\", \"context\": \"...\", "
            "\"suggested_responses\": [...], \"reasoning\": \"...\"}"
        )
        text = self._generate(prompt)
        try:
            return json.loads(self._clean_json_response(text))
        except json.JSONDecodeError:
            return {
                "problem_statement": text,
                "context": "Generated by Ollama (local)",
                "suggested_responses": [],
                "reasoning": "Local model analysis",
            }

    def generate_solution(self, problem_info: dict) -> dict:
        """Generate a solution for the given problem."""
        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"Given this problem:\n{json.dumps(problem_info, indent=2)}\n\n"
            "Provide a solution in JSON format:\n"
            "{\"solution\": {\"code\": \"...\", \"problem_statement\": \"...\", "
            "\"context\": \"...\", \"suggested_responses\": [...], "
            "\"reasoning\": \"...\"}}\n"
            "Return ONLY the JSON object."
        )

        text = self._generate(prompt)
        try:
            return json.loads(self._clean_json_response(text))
        except json.JSONDecodeError:
            return {
                "solution": {
                    "code": text,
                    "problem_statement": problem_info.get("problem_statement", ""),
                    "context": "Generated by Ollama",
                    "suggested_responses": [],
                    "reasoning": "Local model analysis",
                }
            }

    def debug_with_images(
        self, problem_info: dict, current_code: str, image_paths: list[str]
    ) -> dict:
        """Debug solution (limited vision support)."""
        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"Original problem: {json.dumps(problem_info, indent=2)}\n"
            f"Current code: {current_code}\n\n"
            "The user has provided debug screenshots. Please analyze and "
            "provide an updated solution in JSON format:\n"
            "{\"solution\": {\"code\": \"...\", \"problem_statement\": \"...\", "
            "\"context\": \"...\", \"suggested_responses\": [...], "
            "\"reasoning\": \"...\"}}\n"
            "Return ONLY the JSON object."
        )

        text = self._generate(prompt)
        try:
            return json.loads(self._clean_json_response(text))
        except json.JSONDecodeError:
            return {
                "solution": {
                    "code": text,
                    "problem_statement": problem_info.get("problem_statement", ""),
                    "context": "Debug feedback from Ollama",
                    "suggested_responses": [],
                    "reasoning": "Local model debug analysis",
                }
            }

    def chat(self, message: str) -> str:
        """Send a chat message."""
        return self._generate(message)

    def analyze_audio(self, audio_data: bytes, mime_type: str) -> dict:
        """Audio analysis (not supported by most Ollama models)."""
        text = self._generate(
            f"{SYSTEM_PROMPT}\n\n"
            "The user has provided an audio clip. Since this model doesn't "
            "support audio input directly, please let the user know and "
            "suggest they type their question instead."
        )
        return {"text": text, "timestamp": int(time.time() * 1000)}

    def test_connection(self) -> tuple[bool, str | None]:
        """Test if Ollama is reachable."""
        try:
            resp = self._client.get(f"{self._base_url}/api/tags")
            if resp.status_code == 200:
                # Also test generation
                self._generate("Hello")
                return True, None
            return False, f"Ollama returned status {resp.status_code}"
        except httpx.ConnectError:
            return False, f"Cannot connect to Ollama at {self._base_url}"
        except Exception as e:
            return False, str(e)

    def get_provider_name(self) -> str:
        return "ollama"

    def get_model_name(self) -> str:
        return self._model

    def close(self) -> None:
        """Close the HTTP client."""
        self._client.close()
