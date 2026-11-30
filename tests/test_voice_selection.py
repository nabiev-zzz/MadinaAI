import unittest
from types import SimpleNamespace

from app.voice.speech import choose_preferred_voice


class VoiceSelectionTests(unittest.TestCase):
    def test_prefers_likely_female_voice(self):
        voices = [
            SimpleNamespace(name="Microsoft David Desktop", id="david"),
            SimpleNamespace(name="Microsoft Zira Desktop", id="zira"),
        ]
        self.assertEqual(choose_preferred_voice(voices).id, "zira")

    def test_falls_back_to_first_voice(self):
        voices = [SimpleNamespace(name="System Voice", id="default")]
        self.assertEqual(choose_preferred_voice(voices).id, "default")

    def test_returns_none_when_no_voices_exist(self):
        self.assertIsNone(choose_preferred_voice([]))


if __name__ == "__main__":
    unittest.main()
