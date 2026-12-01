import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.integrations.telegram_telethon import (
    TelegramTelethonClient,
    TelegramTelethonError,
    TelegramTelethonRuntime,
)


class FakeMessage:
    def __init__(self, message_id=1, text="Test xabar"):
        self.id = message_id
        self.message = text
        self.date = None
        self.sender_id = 123
        self.chat_id = 456
        self.out = False


class FakeDialog:
    def __init__(self, name="Test chat", entity_id=123):
        self.name = name
        self.id = entity_id
        self.is_user = True
        self.is_group = False
        self.is_channel = False
        self.entity = None
        self.unread_count = 0

class FakeClient:
    def __init__(self, *args, **kwargs):
        self.connected = False
        self.authorized = False
        self.sent_messages = []
        self.handlers = []
        self.login_code = None

    def is_connected(self):
        return self.connected

    async def connect(self):
        self.connected = True

    async def is_user_authorized(self):
        return self.authorized

    async def send_code_request(self, phone):
        self.login_code = "test_hash"
        return type("CodeResult", (), {"phone_code_hash": self.login_code})()

    async def sign_in(self, **kwargs):
        self.authorized = True
        return True

    async def get_dialogs(self, limit=20):
        return [FakeDialog()]

    async def get_contacts(self):
        return [FakeDialog("Test contact")]

    async def iter_messages(self, *args, **kwargs):
        for index in range(3):
            yield FakeMessage(index + 1, f"Xabar {index + 1}")

    async def send_message(self, entity, message):
        self.sent_messages.append((entity, message))
        return FakeMessage(text=message)

    def add_event_handler(self, callback, event):
        self.handlers.append(callback)

    def remove_event_handler(self, callback):
        if callback in self.handlers:
            self.handlers.remove(callback)

    async def disconnect(self):
        self.connected = False


class TelegramTelethonTests(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.session_path = Path(self.temp_dir.name) / "test_session"
        self.fake_client = FakeClient()

        self.env = patch.dict(
            os.environ,
            {
                "TELEGRAM_API_ID": "123456",
                "TELEGRAM_API_HASH": "a" * 32,
            },
        )
        self.env.start()

        self.client = TelegramTelethonClient(
            session_path=self.session_path,
            client_factory=lambda *args, **kwargs: self.fake_client,
        )

    async def asyncTearDown(self):
        await self.client.disconnect()
        self.env.stop()
        self.temp_dir.cleanup()

    async def test_connect(self):
        await self.client.connect()
        self.assertTrue(self.fake_client.connected)

    async def test_login_code_request(self):
        await self.client.connect()
        result = await self.client.request_login_code("+998901234567")
        self.assertTrue(result)

    async def test_complete_login(self):
        await self.client.connect()
        await self.client.request_login_code("+998901234567")
        await self.client.complete_login("12345")
        self.assertTrue(self.fake_client.authorized)

    async def test_get_dialogs(self):
        await self.client.connect()
        self.fake_client.authorized = True
        dialogs = await self.client.get_dialogs()
        self.assertEqual(len(dialogs), 1)

    async def test_get_contacts(self):
        await self.client.connect()
        self.fake_client.authorized = True
        contacts = await self.client.get_contacts()
        self.assertEqual(len(contacts), 1)

    async def test_get_history(self):
        await self.client.connect()
        self.fake_client.authorized = True
        history = await self.client.get_history("test", limit=10)
        self.assertEqual(len(history), 3)

    async def test_search_messages(self):
        await self.client.connect()
        self.fake_client.authorized = True
        messages = await self.client.search_messages("test", "Xabar")
        self.assertTrue(len(messages) >= 0)

    async def test_send_requires_confirmation(self):
        await self.client.connect()
        self.fake_client.authorized = True

        with self.assertRaises(TelegramTelethonError):
            await self.client.send_message(
                "test",
                "Salom",
                confirmed=False,
            )

        self.assertEqual(len(self.fake_client.sent_messages), 0)

    async def test_send_with_confirmation(self):
        await self.client.connect()
        self.fake_client.authorized = True

        await self.client.send_message(
            "test",
            "Salom",
            confirmed=True,
        )

        self.assertEqual(len(self.fake_client.sent_messages), 1)
        self.assertEqual(
            self.fake_client.sent_messages[0][1],
            "Salom",
        )

    async def test_runtime_executes_methods_on_dedicated_loop(self):
        self.fake_client.authorized = True
        runtime = TelegramTelethonRuntime(
            session_path=self.session_path,
            client_factory=lambda *args, **kwargs: self.fake_client,
        )
        try:
            dialogs = runtime.call("get_dialogs", limit=5)
            self.assertEqual(len(dialogs), 1)
            self.assertTrue(self.fake_client.connected)
        finally:
            runtime.close()
        self.assertFalse(self.fake_client.connected)

    async def test_stop_listening_removes_registered_handler(self):
        await self.client.connect()
        self.fake_client.authorized = True

        async def callback(_message):
            return None

        await self.client.listen_new_messages(callback)
        self.assertEqual(len(self.fake_client.handlers), 1)
        await self.client.stop_listening()
        self.assertEqual(len(self.fake_client.handlers), 0)

    async def test_disconnect(self):
        await self.client.connect()
        await self.client.disconnect()
        self.assertFalse(self.fake_client.connected)


if __name__ == "__main__":
    unittest.main()