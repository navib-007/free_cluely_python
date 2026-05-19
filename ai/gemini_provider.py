"""
Google Gemini AI provider.

Uses the ``google-generativeai`` Python SDK to communicate with
Google's Gemini models (default: gemini-2.0-flash for speed).
"""

import base64
import json
import logging
import re
import time
from pathlib import Path

import google.generativeai as genai

from ai.base_provider import BaseAIProvider
from config.settings import SYSTEM_PROMPT, GEMINI_MODEL

logger = logging.getLogger(__name__)


class GeminiProvider(BaseAIProvider):
    """
    Google Gemini AI provider.

    Parameters
    ----------
    api_key : str
        Google AI Studio API key.
    model_name : str, optional
        Gemini model to use. Defaults to ``GEMINI_MODEL`` from settings.
    """

    def __init__(self, api_key: str, model_name: str | None = None) -> None:
        self._api_key = api_key
        self._model_name = model_name or GEMINI_MODEL

        # Configure the SDK
        genai.configure(api_key=api_key)
        self._model = genai.GenerativeModel(self._model_name)

        logger.info(f"GeminiProvider initialized with model: {self._model_name}")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_json_response(text: str) -> str:
        """Remove markdown code block wrappers from JSON responses."""
        text = re.sub(r"^```(?:json)?\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
        return text.strip()

    @staticmethod
    def _file_to_part(image_path: str, mime_type: str = "image/png") -> dict:
        """Read a file and return a Gemini-compatible inline data part."""
        data = Path(image_path).read_bytes()
        return {
            "inline_data": {
                "data": base64.b64encode(data).decode("utf-8"),
                "mime_type": mime_type,
            }
        }

    def _image_part(self, image_path: str):
        """Create a PIL Image for upload to Gemini."""
        from PIL import Image as PILImage
        return PILImage.open(image_path)

    # ------------------------------------------------------------------
    # BaseAIProvider Implementation
    # ------------------------------------------------------------------

    def analyze_image(self, image_path: str) -> dict:
        """Analyze a single image and return natural language description."""
        try:
            img = self._image_part(image_path)

            prompt = (
                f"{SYSTEM_PROMPT}\n\n"
                "Describe the content of this image in a short, concise answer. "
                "In addition to your main answer, suggest several possible actions "
                "or responses the user could take next based on the image. "
                "Do not return a structured JSON object, just answer naturally "
                "as you would to a user. Be concise and brief."
            )

            response = self._model.generate_content([prompt, img])
            text = response.text

            return {"text": text, "timestamp": int(time.time() * 1000)}

        except Exception as e:
            logger.error(f"Error analyzing image: {e}")
            raise

    def extract_problem_from_images(self, image_paths: list[str]) -> dict:
        """Extract structured problem info from images."""
        try:
            images = [self._image_part(p) for p in image_paths]

            prompt = (
                f"{SYSTEM_PROMPT}\n\n"
                "You are a wingman. Please analyze these images and extract "
                "the following information in JSON format:\n"
                "{\n"
                '  "problem_statement": "A clear statement of the problem or '
                'situation depicted in the images.",\n'
                '  "context": "Relevant background or context from the images.",\n'
                '  "suggested_responses": ["First possible answer or action", '
                '"Second possible answer or action", "..."],\n'
                '  "reasoning": "Explanation of why these suggestions are '
                'appropriate."\n'
                "}\n"
                "Important: Return ONLY the JSON object, without any markdown "
                "formatting or code blocks."
            )

            response = self._model.generate_content([prompt] + images)
            text = self._clean_json_response(response.text)
            return json.loads(text)

        except Exception as e:
            logger.error(f"Error extracting problem from images: {e}")
            raise

    def generate_solution(self, problem_info: dict) -> dict:
        """Generate a solution for the given problem."""
        try:
            prompt = (
                f"{SYSTEM_PROMPT}\n\n"
                f"Given this problem or situation:\n"
                f"{json.dumps(problem_info, indent=2)}\n\n"
                "Please provide your response in the following JSON format:\n"
                "{\n"
                '  "solution": {\n'
                '    "code": "The code or main answer here.",\n'
                '    "problem_statement": "Restate the problem or situation.",\n'
                '    "context": "Relevant background/context.",\n'
                '    "suggested_responses": ["First possible answer", "..."],\n'
                '    "reasoning": "Explanation of why these suggestions are '
                'appropriate."\n'
                "  }\n"
                "}\n"
                "Important: Return ONLY the JSON object, without any markdown "
                "formatting or code blocks."
            )

            logger.info("Calling Gemini for solution generation...")
            response = self._model.generate_content(prompt)
            text = self._clean_json_response(response.text)
            parsed = json.loads(text)
            logger.info("Solution generated successfully")
            return parsed

        except Exception as e:
            logger.error(f"Error generating solution: {e}")
            raise

    def debug_with_images(
        self, problem_info: dict, current_code: str, image_paths: list[str]
    ) -> dict:
        """Debug a solution using additional screenshots."""
        try:
            images = [self._image_part(p) for p in image_paths]

            prompt = (
                f"{SYSTEM_PROMPT}\n\n"
                "You are a wingman. Given:\n"
                f"1. The original problem or situation: "
                f"{json.dumps(problem_info, indent=2)}\n"
                f"2. The current response or approach: {current_code}\n"
                "3. The debug information in the provided images\n\n"
                "Please analyze the debug information and provide feedback "
                "in this JSON format:\n"
                "{\n"
                '  "solution": {\n'
                '    "code": "The code or main answer here.",\n'
                '    "problem_statement": "Restate the problem or situation.",\n'
                '    "context": "Relevant background/context.",\n'
                '    "suggested_responses": ["First possible answer", "..."],\n'
                '    "reasoning": "Explanation of why these suggestions are '
                'appropriate."\n'
                "  }\n"
                "}\n"
                "Important: Return ONLY the JSON object, without any markdown "
                "formatting or code blocks."
            )

            response = self._model.generate_content([prompt] + images)
            text = self._clean_json_response(response.text)
            parsed = json.loads(text)
            logger.info("Debug solution generated successfully")
            return parsed

        except Exception as e:
            logger.error(f"Error debugging with images: {e}")
            raise

    def chat(self, message: str) -> str:
        """Send a chat message and get a response."""
        try:
            response = self._model.generate_content(message)
            return response.text
        except Exception as e:
            logger.error(f"Error in chat: {e}")
            raise

    def analyze_audio(self, audio_data: bytes, mime_type: str) -> dict:
        """Analyze audio data (base64-decoded bytes)."""
        try:
            b64_data = base64.b64encode(audio_data).decode("utf-8")

            # Create inline data part for Gemini
            audio_part = {
                "inline_data": {
                    "data": b64_data,
                    "mime_type": mime_type,
                }
            }

            prompt = (
                f"{SYSTEM_PROMPT}\n\n"
                "Describe this audio clip in a short, concise answer. "
                "In addition to your main answer, suggest several possible "
                "actions or responses the user could take next based on the "
                "audio. Do not return a structured JSON object, just answer "
                "naturally as you would to a user and be concise."
            )

            response = self._model.generate_content([prompt, audio_part])
            text = response.text

            return {"text": text, "timestamp": int(time.time() * 1000)}

        except Exception as e:
            logger.error(f"Error analyzing audio: {e}")
            raise

    def test_connection(self) -> tuple[bool, str | None]:
        """Test if Gemini is reachable."""
        try:
            response = self._model.generate_content("Hello")
            if response.text:
                return True, None
            return False, "Empty response from Gemini"
        except Exception as e:
            return False, str(e)

    def get_provider_name(self) -> str:
        return "gemini"

    def get_model_name(self) -> str:
        return self._model_name
