"""Persian sentence → Pinglish.  Run: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from converter import convert, convert_word, english_terms, sentence_to_pinglish, to_finglish, tokenize  # noqa: E402


def pinglish(text):
    return sentence_to_pinglish(text)[0]


class Pinglish(unittest.TestCase):
    def test_sentences(self):
        for persian, expected in {
            "روزت چطور بود؟": "roozat chetor bood?",
            "صبح بخیر، دوست من": "sobh bekheyr, doost-e man",
            "خانه ما": "khane-ye ma",
            "صدای تو": "sedaye to",
            "کتاب‌های من": "ketabhaye man",
            "اسمت چیه؟": "esmet chiye?",
            "": "",
        }.items():
            self.assertEqual(pinglish(persian), expected)

    def test_typed_back(self):
        for persian in ("روزت چطور بود؟", "صبح بخیر، دوست من", "خانه ما نزدیک دریا است.", "صدای تو", "بعد از ظهر"):
            self.assertEqual(convert(pinglish(persian)), persian)

    def test_quotes_numbers_and_lines_stay(self):
        self.assertEqual(pinglish('از "Agents" ساعت ۵\nسلام'), 'az "Agents" saat 5\nsalam')

    def test_no_link_over_a_mark_or_line(self):
        self.assertEqual(pinglish("دوست، من"), "doost, man")
        self.assertEqual(pinglish("دوست\nمن"), "doost\nman")

    def test_words_keep_their_persian(self):
        self.assertEqual(sentence_to_pinglish("دوست من")[1], {"doost-e": "دوست", "man": "من"})

    def test_unknown_word(self):
        self.assertTrue(pinglish("ژخضظغ"))

    def test_typing_the_linking_e(self):
        self.assertEqual(convert("doost-e man"), "دوست من")
        self.assertEqual(convert("seda-ye to"), "صدای تو")
        self.assertEqual(tokenize("doost-e man")[0], ("doost-e", " ", False))
        self.assertEqual([t[0] for t in tokenize("e-mail pre-exam")], ["e", "mail", "pre", "exam"])

    def test_everyday_typing_is_unchanged(self):
        for typed, persian in {"salam": "سلام", "ketab": "کتاب", "man": "من", "shode": "شده", "bad": "بد", "kheili": "خیلی"}.items():
            self.assertEqual(convert_word(typed)[0][0], persian)

    def test_spoken_words(self):
        self.assertEqual(to_finglish("مبارک"), "mobarak")


class EnglishTerms(unittest.TestCase):
    def test_heard_terms(self):
        for heard, shown in {
            "من یک ایجنت ساختم": "من یک Agent ساختم",
            "ایجنت‌ها و CRM": "Agents و CRM",
            "ایجنت های جدید.": "Agents جدید.",
            "سی آر ام؟": "CRM؟",
            "ای‌پی‌آی": "API",
            "سلام، حالت چطوره؟": "سلام، حالت چطوره؟",
            "ایجنتی": "ایجنتی",
        }.items():
            self.assertEqual(english_terms(heard), shown)


if __name__ == "__main__":
    unittest.main()
