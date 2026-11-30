import unittest
from unittest.mock import Mock

from app.core.assistant import MadinaAssistant


class AssistantSpeechTests(unittest.TestCase):
    def make_assistant(self):
        assistant = MadinaAssistant.__new__(MadinaAssistant)
        assistant.speech = Mock()
        assistant.ui_event = Mock()
        return assistant

    def test_every_nonempty_user_facing_message_is_spoken(self):
        assistant = self.make_assistant()
        messages = [
            "Madina tayyor.",
            "Hozir soat 12:30.",
            "Savolingizni AI orqali tahlil qilyapman.",
            "Sizga yordam beraman.",
        ]

        for message in messages:
            assistant._say(message)

        self.assertEqual(
            [call.args[0] for call in assistant.speech.speak.call_args_list],
            messages,
        )

    def test_empty_message_is_not_sent_to_speech_engine(self):
        assistant = self.make_assistant()
        assistant._say("   ")
        assistant.speech.speak.assert_not_called()


if __name__ == "__main__":
    unittest.main()
