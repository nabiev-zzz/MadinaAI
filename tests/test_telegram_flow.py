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


class TelegramUserLoginFlowTests(unittest.TestCase):
    def make_assistant(self, stage="phone"):
        assistant = MadinaAssistant.__new__(MadinaAssistant)
        assistant.telegram_flow = None
        assistant.telegram_user_flow = {"stage": stage}
        assistant.github_flow = None
        assistant.book_reading = None
        assistant.session_expires_at = 0.0
        assistant.session_timeout_seconds = 300
        assistant.awaiting_command = False
        assistant.ui_event = Mock()
        assistant._say = Mock()
        assistant._telegram_user_call = Mock()
        return assistant

    def test_phone_is_sent_to_private_login_handler_without_heard_caption(self):
        assistant = self.make_assistant("phone")
        assistant._telegram_user_call.return_value = "Kod yuborildi"

        assistant._handle_phrase("+998901234567")

        assistant._telegram_user_call.assert_called_once_with(
            "request_login_code", "+998901234567"
        )
        self.assertEqual(assistant.telegram_user_flow["stage"], "login_code")
        self.assertFalse(
            any(call.args[0] == "heard" for call in assistant.ui_event.call_args_list)
        )

    def test_two_factor_stage_and_success_clear_private_input(self):
        assistant = self.make_assistant("login_code")
        assistant._telegram_user_call.side_effect = [
            "TWO_FACTOR_REQUIRED",
            "Telegram akkauntiga muvaffaqiyatli ulandingiz.",
        ]

        assistant._handle_phrase("12345")
        self.assertEqual(assistant.telegram_user_flow["stage"], "two_factor")
        assistant._handle_phrase("private-password")

        self.assertIsNone(assistant.telegram_user_flow)
        assistant.ui_event.assert_any_call("secure_input", "off")
        self.assertFalse(
            any(call.args[0] == "heard" for call in assistant.ui_event.call_args_list)
        )

    def test_cancel_private_login_flow(self):
        assistant = self.make_assistant("phone")

        assistant._handle_phrase("bekor")

        assistant._telegram_user_call.assert_not_called()
        self.assertIsNone(assistant.telegram_user_flow)
        assistant.ui_event.assert_any_call("secure_input", "off")


if __name__ == "__main__":
    unittest.main()
