import unittest
from unittest.mock import Mock, patch

from app.core.assistant import MadinaAssistant


class TelegramVoiceFlowTests(unittest.TestCase):
    def make_assistant(self):
        assistant = MadinaAssistant.__new__(MadinaAssistant)
        assistant.telegram_flow = {"stage": "contact"}
        assistant.speech = Mock()
        assistant.ui_event = Mock()
        return assistant

    def test_flow_requires_user_to_open_chat_and_confirm(self):
        assistant = self.make_assistant()
        with patch("app.integrations.telegram_desktop.search_telegram_contact"):
            assistant._handle_phrase("Ali")
        self.assertEqual(assistant.telegram_flow["stage"], "wait_chat")
        assistant._handle_phrase("tayyor")
        self.assertEqual(assistant.telegram_flow["stage"], "message")
        assistant._handle_phrase("Salom, ertaga uchrashamizmi?")
        self.assertEqual(assistant.telegram_flow["stage"], "confirm")
        with patch("app.integrations.telegram_desktop.send_telegram_message") as send:
            assistant._handle_phrase("ha yubor")
        send.assert_called_once_with("Salom, ertaga uchrashamizmi?")
        self.assertIsNone(assistant.telegram_flow)

    def test_plain_yes_is_not_enough_to_send(self):
        assistant = self.make_assistant()
        assistant.telegram_flow = {"stage": "confirm", "contact": "Ali", "message": "Salom"}
        with patch("app.integrations.telegram_desktop.send_telegram_message") as send:
            assistant._handle_phrase("ha")
        send.assert_not_called()
        self.assertEqual(assistant.telegram_flow["stage"], "confirm")

    def test_cancel_stops_flow_without_sending(self):
        assistant = self.make_assistant()
        with patch("app.integrations.telegram_desktop.send_telegram_message") as send:
            assistant._handle_phrase("bekor")
        send.assert_not_called()
        self.assertIsNone(assistant.telegram_flow)


if __name__ == "__main__":
    unittest.main()
