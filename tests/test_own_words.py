"""Words corrected by hand.  Run: python -m unittest discover tests"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import converter  # noqa: E402

try:
    import main
except (ImportError, AttributeError, OSError):  # not on Windows
    import ctypes

    for name in ("keyboard", "pyautogui", "pyperclip", "pystray", "sounddevice"):
        sys.modules.setdefault(name, MagicMock())
    with patch.object(ctypes, "windll", MagicMock(), create=True), \
         patch.object(ctypes, "WinDLL", MagicMock(), create=True), \
         patch.object(ctypes, "WINFUNCTYPE", lambda *a: (lambda f: f), create=True):
        import main


def change(slot, word, **more):
    slot.update(alternatives=[(word, 1.0)] + slot["alternatives"], selected_idx=0, own=True, **more)


class OwnWords(unittest.TestCase):
    def shown(self, slots):
        return [slot["alternatives"][slot["selected_idx"]][0] for slot in slots]

    def test_only_the_changed_place(self):
        """Two equal words: the other one, and a new one, keep the normal spelling."""
        slots = main._build_word_slots("ya man ya to")
        normal = self.shown(slots)
        change(slots[2], "AI", dictated=True)
        again = main._build_word_slots("ya man ya to ya", previous_slots=slots)
        self.assertEqual(self.shown(again), normal[:2] + ["AI", normal[3], normal[0]])
        self.assertTrue(again[2]["own"] and again[2]["dictated"])

    def test_stays_when_text_is_added_before(self):
        slots = main._build_word_slots("esmesh vnoo hast")
        change(slots[1], "Uno")
        again = main._build_word_slots("salam esmesh vnoo hast", previous_slots=slots)
        self.assertEqual(self.shown(again)[2], "Uno")

    def test_names_keep_their_spelling(self):
        self.assertEqual(main._keep_names("سلام Nafiseh خوبی؟", "Hey, Nafishe, how are you?"), "Hey, Nafiseh, how are you?")
        for persian, english in (("دو Agent داریم", "We have two Agents."), ("با Uno", "With it."), ("سلام", "Hello.")):
            self.assertEqual(main._keep_names(persian, english), english)

    def test_word_that_stays_as_typed(self):
        slots = main._build_word_slots('in "Agents" ast')
        change(slots[1], "ایجنت‌ها")
        again = main._build_word_slots('in "Agents" ast.', previous_slots=slots)
        self.assertEqual(self.shown(again)[1], "ایجنت‌ها")

    def test_remembered_word_can_be_changed_again(self):
        with tempfile.TemporaryDirectory() as folder, \
             patch.object(converter, "USER_DIR", Path(folder)), \
             patch.object(converter, "_USER_CORRECTIONS_PATH", Path(folder) / "user_corrections.txt"), \
             patch.object(converter, "_USER_CORRECTIONS", {}), \
             patch.object(converter, "_ALL_PATCHES", dict(converter._ALL_PATCHES)):
            before = [word for word, _ in converter.convert_word("vnoo", 5)]
            converter.apply_user_correction("vnoo", "Uno AI")
            self.assertEqual([word for word, _ in converter.convert_word("vnoo", 5)], ["Uno AI"] + before)
            self.assertEqual(converter.convert("esmesh vnoo hast").split()[1:3], ["Uno", "AI"])
            self.assertEqual(converter._load_user_corrections(Path(folder) / "user_corrections.txt"), {"vnoo": "Uno AI"})
        converter._rebuild_patch_indexes()


if __name__ == "__main__":
    unittest.main()
