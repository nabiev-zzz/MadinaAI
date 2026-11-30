import tempfile
import unittest
from pathlib import Path
from app.memory.store import ConversationMemory

class ConversationMemoryTests(unittest.TestCase):
    def test_persists_messages_between_instances(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "memory.db"
            first = ConversationMemory(path)
            first.add_message("user", "Menga kino topib ber")
            first.add_message("assistant", "Qaysi janr yoqadi?")
            second = ConversationMemory(path)
            self.assertEqual(second.recent_messages(), [
                {"role": "user", "content": "Menga kino topib ber"},
                {"role": "assistant", "content": "Qaysi janr yoqadi?"},
            ])

    def test_keeps_only_latest_messages(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = ConversationMemory(Path(directory) / "memory.db", max_messages=2)
            memory.add_message("user", "bir")
            memory.add_message("assistant", "ikki")
            memory.add_message("user", "uch")
            self.assertEqual([item["content"] for item in memory.recent_messages()], ["ikki", "uch"])

    def test_clear_removes_history(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = ConversationMemory(Path(directory) / "memory.db")
            memory.add_message("user", "salom")
            memory.clear()
            self.assertEqual(memory.recent_messages(), [])

    def test_rejects_unknown_roles(self):
        with tempfile.TemporaryDirectory() as directory:
            memory = ConversationMemory(Path(directory) / "memory.db")
            with self.assertRaises(ValueError):
                memory.add_message("system", "not allowed")

if __name__ == "__main__":
    unittest.main()
