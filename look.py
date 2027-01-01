"""Colours, text sizes and layout widths of the window.

Colours are roles (surface, primary …) with a light and a dark value, so the
window follows the Windows setting without being rebuilt. Text sizes work like
CSS clamp(): they grow with the window between a smallest and a largest value.
"""
from __future__ import annotations

import sys

import flet as ft

UI_FONT = "Segoe UI"

LIGHT = ft.ColorScheme(
    primary="#4350B8", on_primary="#FFFFFF",
    primary_container="#E6E9FB", on_primary_container="#28317F",
    secondary="#00796B", on_secondary="#FFFFFF",
    secondary_container="#D3F0EA", on_secondary_container="#00483F",
    tertiary="#A86A00", on_tertiary="#FFFFFF",
    tertiary_container="#FFF0C9", on_tertiary_container="#4A3000",
    error="#BA1A1A", on_error="#FFFFFF", error_container="#FFE1DD", on_error_container="#7A0C0C",
    surface="#F3F5FB", on_surface="#171C30", on_surface_variant="#565F78",
    surface_container_lowest="#FFFFFF", surface_container_low="#F7F8FD",
    surface_container="#FFFFFF", surface_container_high="#FFFFFF", surface_container_highest="#E8EBF5",
    outline="#8088A0", outline_variant="#DDE1EE", surface_tint="#4350B8",
)
DARK = ft.ColorScheme(
    primary="#AAB4FF", on_primary="#151C55",
    primary_container="#2C3570", on_primary_container="#DFE2FF",
    secondary="#6AD8C6", on_secondary="#003730",
    secondary_container="#0F4A42", on_secondary_container="#BFF3E9",
    tertiary="#F2BE62", on_tertiary="#402B00",
    tertiary_container="#4D3A10", on_tertiary_container="#FFE3AE",
    error="#FFB4AB", on_error="#690005", error_container="#5C1A1A", on_error_container="#FFDAD6",
    surface="#0F1322", on_surface="#E7E9F6", on_surface_variant="#A5ADC6",
    surface_container_lowest="#0B0E1A", surface_container_low="#141929",
    surface_container="#1A2034", surface_container_high="#20273E", surface_container_highest="#2C344E",
    outline="#7E87A3", outline_variant="#2E3650", surface_tint="#AAB4FF",
)

# Text sizes: (smallest, largest). 1 is the size in a normal 1280 px window.
SIZES = {
    "small": (12, 13),
    "body": (13, 15),
    "heading": (14, 16),
    "title": (18, 22),
    "input": (15, 17),
    "persian": (21, 27),
}
_NARROW, _WIDE = 400, 1280  # the sizes grow between these window widths

TWO_COLUMNS_FROM = 820  # narrower windows show one box below the other
_LINE = 70              # longest comfortable line, in characters
_CHARACTER = 0.52       # average width of a character, as a share of its size
_CARD_PADDING = 40
GAP = 16

MIN_WINDOW = (360, 480)
START_WINDOW = (1280, 860)


def fluid(name: str, width: float) -> int:
    """Text size for this window width, never outside its smallest and largest value."""
    smallest, largest = SIZES[name]
    share = min(max((width - _NARROW) / (_WIDE - _NARROW), 0), 1)
    return round(smallest + (largest - smallest) * share)


def content_width(width: float) -> float:
    """Width of the content: lines stay near 70 characters, however wide the window is."""
    card = _LINE * _CHARACTER * SIZES["input"][1] + _CARD_PADDING
    limit = 2 * card + GAP if width >= TWO_COLUMNS_FROM else card
    return min(width - 2 * margin(width), round(limit))


def margin(width: float) -> int:
    return 12 if width < 560 else 24


def theme(scheme: ft.ColorScheme) -> ft.Theme:
    return ft.Theme(
        color_scheme=scheme,
        font_family=UI_FONT,
        scaffold_bgcolor=scheme.surface,
        tooltip_theme=ft.TooltipTheme(wait_duration=500),
    )


def _screen() -> tuple[int, int] | None:
    """Free screen area without the taskbar, in the same units as the window size."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        area = wintypes.RECT()
        if not ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(area), 0):
            return None
        scale = ctypes.windll.user32.GetDpiForSystem() / 96
        return int((area.right - area.left) / scale), int((area.bottom - area.top) / scale)
    except Exception:
        return None


def window_size(wanted: tuple[int, int], screen: tuple[int, int] | None = None) -> tuple[int, int]:
    """The wanted window size, made smaller if the screen is smaller."""
    screen = screen or _screen()
    if not screen:
        return wanted
    return tuple(max(low, min(want, int(room * 0.96))) for want, room, low in zip(wanted, screen, MIN_WINDOW))
