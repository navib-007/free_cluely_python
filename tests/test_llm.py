"""
Tests for AI providers.
Run with: pytest tests/test_llm.py -v

Note: Gemini tests require GEMINI_API_KEY in .env.
      Ollama tests require Ollama running locally.
      Both can be skipped with markers.
"""

import os
import sys
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class TestLLMRouter:

    def test_no_provider_raises(self):
        """Router with no config should raise on access."""
        from ai.llm_router import LLMRouter
        with patch.dict(os.environ, {"GEMINI_API_KEY": "", "USE_OLLAMA": "false"}):
            # Re-import to pick up patched env
            import importlib
            import config.settings as settings
            importlib.reload(settings)

            router = LLMRouter.__new__(LLMRouter)
            router._provider = None

            with pytest.raises(RuntimeError, match="No AI provider configured"):
                _ = router.provider

    def test_get_current_config_no_provider(self):
        from ai.llm_router import LLMRouter
        router = LLMRouter.__new__(LLMRouter)
        router._provider = None
        config = router.get_current_config()
        assert config["provider"] == "none"
        assert config["is_ollama"] is False


class TestGeminiProvider:

    @pytest.mark.skipif(
        not os.getenv("GEMINI_API_KEY"),
        reason="GEMINI_API_KEY not set — skipping live Gemini test"
    )
    def test_live_connection(self):
        from ai.gemini_provider import GeminiProvider
        provider = GeminiProvider(api_key=os.environ["GEMINI_API_KEY"])
        success, error = provider.test_connection()
        assert success is True, f"Connection failed: {error}"

    def test_clean_json_response(self):
        from ai.gemini_provider import GeminiProvider
        raw = '```json\n{"key": "value"}\n```'
        cleaned = GeminiProvider._clean_json_response(raw)
        assert cleaned == '{"key": "value"}'

    def test_clean_json_no_wrapper(self):
        from ai.gemini_provider import GeminiProvider
        raw = '{"key": "value"}'
        cleaned = GeminiProvider._clean_json_response(raw)
        assert cleaned == '{"key": "value"}'


class TestOllamaProvider:

    @pytest.mark.skipif(
        os.getenv("CI") == "true",
        reason="Ollama not available in CI"
    )
    def test_get_models_no_ollama(self):
        """Should return empty list when Ollama is not running."""
        from ai.ollama_provider import OllamaProvider
        provider = OllamaProvider.__new__(OllamaProvider)
        import httpx
        provider._client = httpx.Client(timeout=httpx.Timeout(2.0))
        provider._model = "test"
        provider._base_url = "http://localhost:19999"  # Wrong port

        models = provider.get_available_models()
        assert isinstance(models, list)

    def test_clean_json_response(self):
        from ai.ollama_provider import OllamaProvider
        raw = "```\n{\"a\": 1}\n```"
        cleaned = OllamaProvider._clean_json_response(raw)
        assert cleaned == '{"a": 1}'

    @pytest.mark.skipif(
        not os.getenv("TEST_OLLAMA"),
        reason="Set TEST_OLLAMA=true to run live Ollama tests"
    )
    def test_live_ollama_connection(self):
        from ai.ollama_provider import OllamaProvider
        provider = OllamaProvider()
        success, error = provider.test_connection()
        assert success is True, f"Ollama connection failed: {error}"
