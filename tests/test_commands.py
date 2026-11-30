import unittest

from app.core.commands import parse_voice_command


class VoiceCommandTests(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(parse_voice_command("soat nechi bo'ldi").name, "clock")

    def test_calendar(self):
        self.assertEqual(parse_voice_command("kalendarni ko'rsat").name, "calendar")

    def test_uzbek_word_timer(self):
        command = parse_voice_command("besh daqiqalik taymer")
        self.assertEqual(command.name, "timer_start")
        self.assertEqual(command.seconds, 300)

    def test_numeric_timer(self):
        command = parse_voice_command("10 daqiqalik taymer")
        self.assertEqual(command.seconds, 600)

    def test_cancel_timer(self):
        self.assertEqual(parse_voice_command("taymerni bekor qil").name, "timer_cancel")


if __name__ == "__main__":
    unittest.main()
