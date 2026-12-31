"""Offline translation.  Run: python -m unittest discover tests"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import translate_online  # noqa: E402
import translator  # noqa: E402
from translator import split_sentences, tidy_persian, translate  # noqa: E402

HAVE_MODELS = translator.available("en", "fa") and translator.available("fa", "en")


class Text(unittest.TestCase):
    def test_sentences(self):
        self.assertEqual(split_sentences("Hi! Dr. Smith is here. See you?"), ["Hi!", "Dr. Smith is here.", "See you?"])
        self.assertEqual(split_sentences("It costs 3.5 euros"), ["It costs 3.5 euros"])

    def test_tidy(self):
        self.assertEqual(tidy_persian("من می خواهم, نمی دانم?"), "من می‌خواهم، نمی‌دانم؟")
        self.assertEqual(tidy_persian("کتاب های من"), "کتاب‌های من")
        self.assertEqual(tidy_persian("قدیمی است"), "قدیمی است")

    def test_quotes_travel_as_stand_ins(self):
        seen = []

        def engine(text, source, target):
            seen.append(text)
            return text.upper()

        self.assertEqual(translate('use "my Agents" now', "en", "de", engine), 'USE "my Agents" NOW')
        self.assertEqual(seen, ["use ZQ1 now"])

    def test_lost_stand_in(self):
        engine = lambda text, source, target: text.replace("ZQ1", "").upper()  # noqa: E731
        self.assertEqual(translate('use "my Agents" now', "en", "de", engine), 'USE "my Agents" NOW')

    def test_nothing_to_translate(self):
        engine = mock.Mock(side_effect=AssertionError)
        for text in ("", "  ", "123", '"Agents"', '"Agents", "AI"'):
            self.assertEqual(translate(text, "en", "fa", engine), text)


@unittest.skipUnless(HAVE_MODELS, "run scripts/get_models.py first")
class Models(unittest.TestCase):
    # Same output as Mozilla's own engine for these sentences.
    def test_english_to_persian(self):
        self.assertEqual(translate("Hello, how are you today?", "en", "fa"), "سلام، امروز حالتون چطوره؟")
        self.assertEqual(
            translate("Unfortunately I can't come tonight because I have to work late.", "en", "fa"),
            "متاسفانه امشب نمی‌توانم بیایم چون باید تا دیروقت کار کنم.",
        )

    def test_persian_to_english(self):
        self.assertEqual(translate("خیلی دلم برات تنگ شده.", "fa", "en"), "I miss you so much.")

    def test_quotes_and_lines(self):
        out = translate('I use "Agents".\n\nThank you!', "en", "fa")
        self.assertIn('"Agents"', out)
        self.assertEqual(out.count("\n"), 2)

    def test_very_long_sentence(self):
        self.assertTrue(translate("we went home and " * 80, "en", "fa"))


class Online(unittest.TestCase):
    def ask(self, service, answer):
        reply = mock.MagicMock()
        reply.__enter__.return_value.read.return_value = json.dumps(answer).encode()
        config = {"service": service, "google_key": "g", "microsoft_key": "m", "microsoft_region": "westeurope"}
        with mock.patch("urllib.request.urlopen", return_value=reply) as urlopen:
            out = translate("Hi", "en", "fa", translate_online.engine(config))
        return out, urlopen.call_args[0][0]

    def test_google(self):
        out, request = self.ask("google", {"data": {"translations": [{"translatedText": "سلام"}]}})
        self.assertEqual(out, "سلام")
        self.assertEqual(request.host, "translation.googleapis.com")
        self.assertNotIn("key", request.full_url)
        self.assertEqual(json.loads(request.data)["target"], "fa")

    def test_microsoft(self):
        out, request = self.ask("microsoft", [{"translations": [{"text": "سلام", "to": "fa"}]}])
        self.assertEqual(out, "سلام")
        self.assertEqual(request.host, "api.cognitive.microsofttranslator.com")
        self.assertEqual(json.loads(request.data), [{"Text": "Hi"}])

    def test_no_connection(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError):
            with self.assertRaises(translator.TranslationError):
                translate("Hi", "en", "fa", translate_online.engine({"service": "google", "google_key": "g"}))


if __name__ == "__main__":
    unittest.main()
