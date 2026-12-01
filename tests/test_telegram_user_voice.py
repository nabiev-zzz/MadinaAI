import unittest
from unittest.mock import Mock

from app.core.assistant import MadinaAssistant
from app.core.commands import parse_voice_command


class TelegramUserVoiceCommandTests(unittest.TestCase):
    def test_read_chat_history(self):
        command = parse_voice_command("telegram 123456 tarixini oqi")
        self.assertEqual(command.name, "telegram_user_history")
        self.assertEqual(command.argument, "123456")

    def test_search_inside_selected_chat(self):
        command = parse_voice_command("telegram @ali_123 ichida salom qidir")
        self.assertEqual(command.name, "telegram_user_search")
        self.assertEqual(command.argument, "@ali_123|salom")

    def test_start_and_stop_incoming_notifications(self):
        self.assertEqual(
            parse_voice_command("telegram yangi xabarlarni tingla").name,
            "telegram_user_listen_start",
        )
        self.assertEqual(
            parse_voice_command("telegram tinglashni to'xtat").name,
            "telegram_user_listen_stop",
        )

    def test_start_telethon_send_flow(self):
        self.assertEqual(
            parse_voice_command("telegram akkauntdan xabar yubor").name,
            "telegram_user_send_start",
        )


class TelegramUserSendFlowTests(unittest.TestCase):
    def make_assistant(self):
        assistant = MadinaAssistant.__new__(MadinaAssistant)
        assistant.telegram_user_flow = {"stage": "send_recipient"}
        assistant.ui_event = Mock()
        assistant._say = Mock()
        assistant._telegram_user_call = Mock(return_value="sent")
        return assistant

    def test_sending_requires_exact_confirmation_and_uses_confirmed_flag(self):
        assistant = self.make_assistant()
        assistant._handle_telegram_user_phrase("123456")
        self.assertEqual(assistant.telegram_user_flow["stage"], "send_message")

        assistant._handle_telegram_user_phrase("Salom, ertaga uchrashamizmi?")
        self.assertEqual(assistant.telegram_user_flow["stage"], "send_confirm")

        assistant._handle_telegram_user_phrase("ha")
        assistant._telegram_user_call.assert_not_called()
        self.assertEqual(assistant.telegram_user_flow["stage"], "send_confirm")

        assistant._handle_telegram_user_phrase("ha yubor")
        assistant._telegram_user_call.assert_called_once_with(
            "send_message",
            123456,
            "Salom, ertaga uchrashamizmi?",
            confirmed=True,
        )
        self.assertIsNone(assistant.telegram_user_flow)

    def test_negative_group_id_is_converted_to_integer(self):
        assistant = self.make_assistant()
        assistant._handle_telegram_user_phrase("-100123456")
        assistant._handle_telegram_user_phrase("Guruhga salom")
        assistant._handle_telegram_user_phrase("ha yubor")
        assistant._telegram_user_call.assert_called_once_with(
            "send_message", -100123456, "Guruhga salom", confirmed=True
        )

    def test_cancel_never_sends_message(self):
        assistant = self.make_assistant()
        assistant._handle_telegram_user_phrase("bekor")
        assistant._telegram_user_call.assert_not_called()
        self.assertIsNone(assistant.telegram_user_flow)

    def test_invalid_recipient_is_rejected(self):
        assistant = self.make_assistant()
        assistant._handle_telegram_user_phrase("not a valid recipient!")
        assistant._telegram_user_call.assert_not_called()
        self.assertEqual(assistant.telegram_user_flow["stage"], "send_recipient")


if __name__ == "__main__":
    unittest.main()
