import unittest

from app.integrations.book_reader import (
    BookReaderError,
    _clean_gutenberg_text,
    _plain_text_url,
    make_reading_chunks,
)


class BookReaderTests(unittest.TestCase):
    def test_removes_gutenberg_boilerplate(self):
        source = (
            "Header\n*** START OF THE PROJECT GUTENBERG EBOOK TEST ***\n"
            "First chapter.\n\nSecond chapter.\n"
            "*** END OF THE PROJECT GUTENBERG EBOOK TEST ***\nFooter"
        )
        cleaned = _clean_gutenberg_text(source)
        self.assertIn("First chapter.", cleaned)
        self.assertIn("Second chapter.", cleaned)
        self.assertNotIn("Header", cleaned)
        self.assertNotIn("Footer", cleaned)

    def test_plain_text_url_requires_https_gutenberg_host(self):
        self.assertEqual(
            _plain_text_url({"text/plain; charset=utf-8": "https://www.gutenberg.org/cache/book.txt"}),
            "https://www.gutenberg.org/cache/book.txt",
        )
        self.assertIsNone(
            _plain_text_url({"text/plain": "https://example.com/book.txt"})
        )
        self.assertIsNone(
            _plain_text_url({"text/html": "https://www.gutenberg.org/book.html"})
        )

    def test_chunks_respect_character_limit(self):
        chunks = make_reading_chunks("A sentence. " * 120, max_chars=100)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 100 for chunk in chunks))

    def test_empty_text_returns_no_chunks(self):
        self.assertEqual(make_reading_chunks("  \n\n  "), [])


if __name__ == "__main__":
    unittest.main()
