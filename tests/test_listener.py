import unittest

from app.voice.listener import contains_wake_word, normalize_text


class WakeWordTests(unittest.TestCase):
    def test_normalize_text(self):
        self.assertEqual(normalize_text("Madina, salom!"), "madina salom")

    def test_wake_word_is_matched_as_a_word(self):
        self.assertTrue(contains_wake_word("Madina, eshityapsanmi?"))

    def test_wake_word_does_not_match_inside_another_word(self):
        self.assertFalse(contains_wake_word("madinaxon"))

    def test_custom_wake_word(self):
        self.assertTrue(contains_wake_word("Aurora yordam ber", "aurora"))


if __name__ == "__main__":
    unittest.main()
