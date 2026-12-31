"""Sentence ends in unpunctuated Persian.  Run: python -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import translator  # noqa: E402
from sentences import PAUSE, punctuate  # noqa: E402

SPOKEN = (
    "سلام امیر خوبی ببین ما قبلاً با هم صحبت کردیم به این نتیجه رسیدیم که مایکروسافت crm 35 رو بیایم "
    "و با هم یک Agent براش درست بکنیم ببین هر وقت وقت کردی به من خبر بده دیگه؟"
)


class Sentences(unittest.TestCase):
    def test_marks(self):
        for heard, expected in {
            "سلام امیر خوبی": "سلام امیر، چطوری؟",
            "سلام خوبین شما": "سلام، چطورید؟",
            "سلام خوبی چه خبر": "سلام، چطوری؟ چه خبر؟",
            "این خبر خیلی خوبه من خوشحالم": "این خبر خیلی خوبه. من خوشحالم",
        }.items():
            self.assertEqual(punctuate(heard), expected)

    def test_unchanged(self):
        for text in (
            "", "سلام", "سلام من کتاب خوبی خریدم", "سلام دیروز هوای خوبی بود", "بیا ببین چی خریدم",
            "سلام. خوبی؟ من خوبم.", "خوبی این کار اینه که سریع تموم میشه", "قیمتش 3.5 یورو است",
            "خط اول\nخط دوم", "من از «کتاب» خوشم میاد",
        ):
            self.assertEqual(punctuate(text), text)

    def test_only_marks_are_added(self):
        plain = SPOKEN.split("ببین", 1)[1]
        self.assertEqual(punctuate(plain).replace(".", "").split(), plain.split())

    def test_pause_counts(self):
        words = "من دیروز کتاب خریدم{} خیلی جالب بود"
        self.assertEqual(punctuate(words.format(PAUSE)), "من دیروز کتاب خریدم. خیلی جالب بود")
        self.assertEqual(punctuate(words.format("")), words.format(""))
        self.assertNotIn(".", punctuate(f"من فکر کردم که{PAUSE} هوا کمی سرد بود"))
        self.assertNotIn(PAUSE, punctuate(f"سلام امیر{PAUSE}، خوبی{PAUSE}؟"))


@unittest.skipUnless(translator.available("fa", "en"), "run scripts/get_models.py first")
class Translated(unittest.TestCase):
    def test_nothing_is_lost(self):
        english = translator.translate(punctuate(SPOKEN), "fa", "en")
        self.assertIn("How are you?", english)
        self.assertIn("let me know when you have time", english)


if __name__ == "__main__":
    unittest.main()
