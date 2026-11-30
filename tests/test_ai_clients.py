import os
import unittest
from unittest.mock import patch

from app.core.ai_clients import AIClient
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
            ai_fallbacks=("openrouter",),
        )

    def test_provider_order_and_fallback(self):
        client = FakeAIClient(self.make_settings(), failures={"gemini"})
        env = {
            "GEMINI_API_KEY": "test-gemini",
            "OPENROUTER_API_KEY": "test-openrouter",
        }
        with patch.dict(os.environ, env, clear=False):
            answer = client.ask("Salom")
        self.assertEqual(answer, "Javob: openrouter")
        self.assertEqual(client.calls, ["gemini", "openrouter"])

    def test_personality_is_warm_and_affectionate(self):
        prompt = AIClient.SYSTEM_PROMPT.lower()
        self.assertIn("virtual yori", prompt)
        self.assertIn("jonim", prompt)
        self.assertIn("mehribon", prompt)

    def test_only_two_providers_are_configured(self):
        client = AIClient(self.make_settings())
        self.assertEqual(
            [provider.name for provider in client._providers()],
            ["gemini", "openrouter"],
        )

    def test_no_keys_does_not_make_request(self):
        client = FakeAIClient(self.make_settings())
        keys = ("GEMINI_API_KEY", "OPENROUTER_API_KEY")
        with patch.dict(os.environ, {key: "" for key in keys}, clear=False):
            answer = client.ask("Salom")
        self.assertIn(".env", answer)
        self.assertEqual(client.calls, [])

    def test_empty_prompt(self):
        client = FakeAIClient(self.make_settings())
        self.assertIn("tushunmadim", client.ask("   "))


if __name__ == "__main__":
    unittest.main()
