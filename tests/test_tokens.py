"""Quotes stay in English, numbers at the start are kept.  Run: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from converter import convert, tokenize  # noqa: E402

LATIN = "abcdefghijklmnopqrstuvwxyz"


def has_latin(text: str) -> bool:
    return any(ch in LATIN for ch in text.lower())


class Quotes(unittest.TestCase):
    def test_quoted_word_stays_english(self):
        self.assertEqual(convert('salam "Agents" chetori?'), 'سلام "Agents" چطوری؟')

    def test_several_words_and_marks_inside(self):
        inside = '"Hello, how are you? 1,000; ok"'
        out = convert(f"salam {inside} chetori")
        self.assertIn(inside, out)
        self.assertFalse(has_latin(out.replace(inside, "")))

    def test_only_quoted(self):
        self.assertEqual(convert('"Technical word in English"'), '"Technical word in English"')

    def test_two_quoted_parts(self):
        out = convert('"AI" va "Machine Learning", salam')
        self.assertTrue(out.startswith('"AI" '))
        self.assertIn('"Machine Learning"، سلام', out)

    def test_curly_quotes(self):
        for quoted in ("“Agents”", "„Agents“", "„Agents”"):
            self.assertEqual(convert(f"salam {quoted}"), f"سلام {quoted}")

    def test_while_typing(self):
        self.assertEqual(convert('salam "Agen'), 'سلام "Agen')
        self.assertEqual(convert('salam "Agen\nsalam'), 'سلام "Agen\nسلام')

    def test_marks_that_do_not_quote(self):
        self.assertFalse(has_latin(convert('monitor 27" salam "" chetori')))
        self.assertIn('"Agents"', convert('monitor 27" va "Agents"'))

    def test_tokens_keep_the_text(self):
        for text in ('salam "Agents"? chetori', '"AI", salam', 'man "a b" va "c"'):
            self.assertEqual("".join(t + p for t, p, _q in tokenize(text)), text)

    def test_text_before_the_first_word(self):
        self.assertEqual(tokenize("5 ta ketab")[0], ("5", " ", True))
        for text in ("5 ta ketab", '("AI") salam', '27" monitor', "12", "1,000 ta"):
            self.assertEqual("".join(t + p for t, p, _a in tokenize(text)), text)
        self.assertEqual(tokenize("  salam"), [("salam", "", False)])

    def test_without_quotes_unchanged(self):
        self.assertEqual(convert("salam, khubi?"), "سلام، خوبی؟")


if __name__ == "__main__":
    unittest.main()
