import unittest
from types import SimpleNamespace

from app.core.assistant import MadinaAssistant


class TextInputRoutingTests(unittest.TestCase):
    def make_assistant(self):
        assistant = MadinaAssistant.__new__(MadinaAssistant)
        assistant.settings = SimpleNamespace(wake_word="madina")
        assistant.received = []
        assistant._handle_phrase = lambda phrase: assistant.received.append(phrase)
        return assistant

    def test_typed_message_gets_wake_word_and_uses_shared_handler(self):
        assistant = self.make_assistant()
        assistant._process_text_input("soat nechi bo'ldi")
        self.assertEqual(assistant.received, ["madina soat nechi bo'ldi"])

    def test_typed_message_does_not_duplicate_existing_wake_word(self):
        assistant = self.make_assistant()
        assistant._process_text_input("Madina, bugun sana")
        self.assertEqual(assistant.received, ["Madina, bugun sana"])

    def test_text_input_preserves_full_message(self):
        assistant = self.make_assistant()
        message = "O'zbekcha musiqa qo'yib ber"
        assistant._process_text_input(message)
        self.assertEqual(assistant.received, ["madina " + message])


if __name__ == "__main__":
    unittest.main()
