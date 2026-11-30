import tempfile
import unittest
from pathlib import Path

from app.computer.word_writer import WordWriter


class WordWriterTests(unittest.TestCase):
    def test_creates_and_appends_to_docx(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            writer = WordWriter(temp_dir)
            path = writer.create_document(open_in_word=False)
            writer.append_text("Bugun suniy intellekt haqida yozamiz.")
            self.assertTrue(path.exists())
            self.assertEqual(path.suffix, ".docx")
            self.assertGreater(path.stat().st_size, 0)

    def test_creates_unique_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            writer_one = WordWriter(temp_dir)
            writer_two = WordWriter(temp_dir)
            first = writer_one.create_document(open_in_word=False)
            second = writer_two.create_document(open_in_word=False)
            self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
