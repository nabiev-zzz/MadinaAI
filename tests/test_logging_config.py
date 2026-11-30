import unittest

from app.core.logging_config import redact_secrets


class SecretRedactionTests(unittest.TestCase):
    def test_api_key_assignment_is_redacted(self):
        result = redact_secrets("GEMINI_API_KEY=abc123")
        self.assertNotIn("abc123", result)
        self.assertIn("[REDACTED]", result)

    def test_bearer_token_is_redacted(self):
        result = redact_secrets("Authorization: Bearer abc.def.123")
        self.assertNotIn("abc.def.123", result)
        self.assertIn("[REDACTED]", result)

    def test_unrelated_message_is_preserved(self):
        message = "MADINA AI ishga tushmoqda."
        self.assertEqual(redact_secrets(message), message)


if __name__ == "__main__":
    unittest.main()
