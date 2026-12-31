"""Sizes and colours of the window: python -m unittest tests.test_look"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import look


def luminance(colour: str) -> float:
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, two: str) -> float:
    dark, light = sorted((luminance(one), luminance(two)))
    return (light + 0.05) / (dark + 0.05)


class Sizes(unittest.TestCase):
    def test_text_never_leaves_its_limits(self):
        for name, (smallest, largest) in look.SIZES.items():
            sizes = [look.fluid(name, width) for width in range(300, 8000, 20)]
            self.assertEqual((sizes[0], sizes[-1]), (smallest, largest))
            self.assertEqual(sizes, sorted(sizes))

    def test_content_width(self):
        for width in (360, 390, 700, 819):
            self.assertLessEqual(look.content_width(width), width - 24)
        self.assertEqual(look.content_width(2560), look.content_width(7680))
        # One box on the widest window holds about 70 characters.
        box = (look.content_width(7680) - look.GAP) / 2 - 40
        self.assertAlmostEqual(box / (17 * 0.52), 70, delta=1)

    def test_window_fits_the_screen(self):
        self.assertEqual(look.window_size((1280, 860), (1920, 1040)), (1280, 860))
        self.assertEqual(look.window_size((1280, 860), (1280, 680)), (1228, 652))
        self.assertEqual(look.window_size((3840, 2160), (1920, 1040)), (1843, 998))


class Colours(unittest.TestCase):
    def test_text_is_readable(self):
        """WCAG AA asks for a contrast of at least 4.5 for normal text."""
        pairs = [
            (text, back)
            for text in ("on_surface", "on_surface_variant", "primary", "error")
            for back in ("surface", "surface_container", "surface_container_low", "surface_container_high")
        ] + [
            ("on_surface", "surface_container_highest"), ("on_primary", "primary"), ("on_error", "error"),
            ("on_primary_container", "primary_container"), ("on_tertiary_container", "tertiary_container"),
        ]
        for scheme in (look.LIGHT, look.DARK):
            for text, back in pairs:
                with self.subTest(dark=scheme is look.DARK, text=text, back=back):
                    self.assertGreaterEqual(contrast(getattr(scheme, text), getattr(scheme, back)), 4.5)

    def test_window_uses_no_fixed_colours(self):
        """A fixed colour would stay the same in dark mode. Only the logo and shadows may."""
        code = (ROOT / "main.py").read_text(encoding="utf-8")
        fixed = re.findall(r"ft\.Colors\.((?:BLUE|INDIGO|RED|TEAL|AMBER|GREY|GREEN)\w*)", code)
        self.assertEqual(fixed, [])


if __name__ == "__main__":
    unittest.main()
