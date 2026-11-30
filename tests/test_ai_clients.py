import os
import unittest
from unittest.mock import patch

from app.core.ai_clients import AIClient, ProviderConfig
from app.core.settings import Settings


class FakeAIClient(AIClient):
    def __init__(self, settings, failures=None):
        super().__init__(settings)
        self.calls = []
        self.failures = failures or set()

    def _request(self, provider, api_key, prompt):
        self.calls.append(provider.name)
        if provider.name in self.failures:
            from app.core.ai_clients import ProviderError
            raise ProviderError("test failure")
        return f"Javob: {provider.name}"


class AIClientTests(unittest.TestCase):
    def make_settings(self):
        return Settings(
            ai_provider="gemini",
            ai_fallbacks=("groq", "openrouter", "deepseek"),
        )

    def test_provider_order_and_fallback(self):
        client = FakeAIClient(self.make_settings(), failures={"gemini"})
        env = {
            "GEMINI_API_KEY": "test-gemini",
            "GROQ_API_KEY": "test-groq",
            "OPENROUTER_API_KEY": "test-openrouter",
            "DEEPSEEK_API_KEY": "test-deepseek",
        }
        with patch.dict(os.environ, env, clear=False):
            answer = client.ask("Salom")
        self.assertEqual(answer, "Javob: groq")
        self.assertEqual(client.calls, ["gemini", "groq"])

    def test_no_keys_does_not_make_request(self):
        client = FakeAIClient(self.make_settings())
        keys = ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "DEEPSEEK_API_KEY")
        with patch.dict(os.environ, {key: "" for key in keys}, clear=False):
            answer = client.ask("Salom")
        self.assertIn(".env", answer)
        self.assertEqual(client.calls, [])

    def test_empty_prompt(self):
        client = FakeAIClient(self.make_settings())
        self.assertIn("tushunmadim", client.ask("   "))


if __name__ == "__main__":
    unittest.main()
