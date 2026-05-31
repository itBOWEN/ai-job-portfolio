import unittest

from text_utils import clean_text, split_text


class TextUtilsTest(unittest.TestCase):
    def test_clean_text_collapses_whitespace(self):
        self.assertEqual(clean_text("hello\n\n world\t!"), "hello world !")

    def test_split_text_uses_overlap(self):
        chunks = split_text("abcdefghijklmnopqrstuvwxyz", chunk_size=10, overlap=2)
        self.assertEqual(chunks, ["abcdefghij", "ijklmnopqr", "qrstuvwxyz"])

    def test_split_text_rejects_invalid_overlap(self):
        with self.assertRaisesRegex(ValueError, "chunk_size"):
            split_text("abc", chunk_size=10, overlap=10)


if __name__ == "__main__":
    unittest.main()
