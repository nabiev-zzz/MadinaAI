import unittest

from app.voice.listener import contains_wake_word, correct_recognized_text, normalize_text


class WakeWordTests(unittest.TestCase):
    def test_normalize_text(self):
        self.assertEqual(normalize_text("Madina, salom!"), "madina salom")

    def test_corrects_common_misheard_technical_terms(self):
        self.assertEqual(correct_recognized_text("reda retud och"), "repository och")
        self.assertEqual(correct_recognized_text("pley rayt"), "playwright")

    def test_does_not_change_unrelated_words(self):
        self.assertEqual(correct_recognized_text("bugun havo yaxshi"), "bugun havo yaxshi")

    def test_corrections_respect_word_boundaries(self):
        self.assertEqual(correct_recognized_text("musiqani qoyib ber"), "musiqa qoyib ber")
        self.assertEqual(correct_recognized_text("musiqani qoyib berdim"), "musiqani qoyib berdim")

    def test_corrects_common_uzbek_music_phrases(self):
        self.assertEqual(correct_recognized_text("musiqani qoyib ber"), "musiqa qoyib ber")
        self.assertEqual(correct_recognized_text("musiqani davom et"), "davom et")
        self.assertEqual(correct_recognized_text("yutubni yop"), "youtube ni yop")

    def test_selects_actionable_vosk_alternative(self):
        from app.voice.listener import SpeechInput
        result = {
            "text": "bugun havo yaxshi",
            "alternatives": [
                {"text": "bugun havo yaxshi", "confidence": 0.61},
                {"text": "musiqani qoyib ber", "confidence": 0.58},
            ],
        }
        self.assertEqual(SpeechInput._choose_hypothesis(result), "musiqa qoyib ber")

    def test_wake_word_is_matched_as_a_word(self):
        self.assertTrue(contains_wake_word("Madina, eshityapsanmi?"))

    def test_wake_word_does_not_match_inside_another_word(self):
        self.assertFalse(contains_wake_word("madinaxon"))

    def test_custom_wake_word(self):
        self.assertTrue(contains_wake_word("Aurora yordam ber", "aurora"))


if __name__ == "__main__":
    unittest.main()
