r"""
Pinglish - Local Pinglish to Persian (Farsi) converter for Windows.

A lightweight desktop helper inspired by Google Translate's Persian transliteration,
but 100% offline and running locally on your PC.

Features (MVP):
- Live converter (type Latin Pinglish -> see Persian)
- Click a Persian word to fix it: alternatives appear in a middle strip with a dropdown
- One-click copy Persian (or both)
- Convert current clipboard content
- Microphone: speak Persian, the text is written into Persian Output as you talk
- System tray (show / hide / convert clipboard / quit)
- X button hides the window (app keeps running in tray). Strg+D or tray menu restores it.
- Esc stops the microphone. Strg+Shift+Q quits fully.
- Clean modern UI via Flet

Run:
    .venv\Scripts\Activate.ps1
    python main.py

Build a standalone Windows exe later with:
    flet build windows --name Pinglish --icon assets/icon.png
"""
import difflib
import json
import os
import re
import sys
import threading
import webbrowser
import time
import ctypes
from ctypes import wintypes
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import flet as ft
import keyboard
import pyautogui
import pyperclip
import pystray
from PIL import Image, ImageDraw

# Local clean converter (no prints)
import look
from sentences import PAUSE, punctuate
from paths import FLET_CLIENT_DIR, FROZEN, PACKAGED, PACKAGED_APP_ID, RES_DIR, USER_DIR, speech_enabled
from converter import apply_user_correction, convert, convert_word, english_terms, persian_punctuation, split_quoted, sentence_to_pinglish, to_finglish, tokenize
from speech_fa import SpeechError, listen_persian, probe_microphone
import translate_online
import translator

# ----------------------------- Windows native helpers (to force window hide like in Qt apps) -----------------------------
def _hide_window_native(title: str):
    """Use Win32 API to force-hide the window by title. This helps make the X button
    truly 'close' the visual window (remove from screen and taskbar) while the process
    and tray icon stay alive. Inspired by how the Qt version uses native hide()."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, title)
        if hwnd:
            # SW_HIDE = 0
            user32.ShowWindow(hwnd, 0)
            # Additional flags to hide from taskbar if needed
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0080)  # SWP_HIDEWINDOW
    except Exception as ex:
        print("Native hide failed:", ex)


def _hide_window_to_tray(page: ft.Page, source: str = "unknown"):
    """Hide the main window but keep the process, tray icon, and hotkey alive."""
    page.window.skip_task_bar = True
    page.window.minimized = True
    page.window.visible = False
    page.update()
    _hide_window_native(page.title)
    _log_launch(f"Window hidden via {source}. Tray and hotkey remain active.")


def _show_window_from_tray(page: ft.Page, source: str = "unknown"):
    """Restore and focus the main window after it was hidden to tray."""
    page.window.visible = True
    page.window.minimized = False
    page.window.skip_task_bar = False
    page.window.focused = True
    page.update()
    _log_launch(f"Window restored via {source}")
    _schedule_native_window_icon()


# Windows taskbar and title-bar icons come from flet.exe, not from Python.
# page.window.icon often never replaces that logo. Paint our .ico onto the
# real window, and give the Flet process its own AppUserModelID so Windows
# does not keep grouping this app under the shared Flet icon.
# The MSIX (Store) version must keep the identity its package gives it.
APP_USER_MODEL_ID = PACKAGED_APP_ID or "Local.Finglish.Desktop"
_native_icons: Dict[str, int] = {"big": 0, "small": 0}


def _window_icon_path() -> Optional[str]:
    """Absolute .ico path. A space-free copy is used because Flet's icon loader drops paths with spaces."""
    ico = APP_DIR / "assets" / "icon.ico"
    if not ico.is_file():
        png = APP_DIR / "assets" / "icon.png"
        return str(png) if png.is_file() else None
    try:
        local = Path(os.environ.get("LOCALAPPDATA", "")) / "Finglish"
        local.mkdir(parents=True, exist_ok=True)
        dest = local / "icon.ico"
        data = ico.read_bytes()
        if not dest.is_file() or dest.read_bytes() != data:
            dest.write_bytes(data)
        return str(dest)
    except Exception as ex:
        _log_launch(f"Could not copy window icon: {ex}")
        return str(ico)


def _load_native_icons(icon_path: str) -> Tuple[int, int]:
    if _native_icons["big"]:
        return _native_icons["big"], _native_icons["small"]
    user32 = ctypes.windll.user32
    user32.LoadImageW.argtypes = [
        wintypes.HINSTANCE,
        wintypes.LPCWSTR,
        wintypes.UINT,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    user32.LoadImageW.restype = wintypes.HANDLE
    image_icon = 1
    lr_loadfromfile = 0x00000010
    big = user32.LoadImageW(None, icon_path, image_icon, 32, 32, lr_loadfromfile) or 0
    small = user32.LoadImageW(None, icon_path, image_icon, 16, 16, lr_loadfromfile) or 0
    _native_icons["big"] = int(big)
    _native_icons["small"] = int(small or big)
    return _native_icons["big"], _native_icons["small"]


def _finglish_window_handles() -> List[int]:
    user32 = ctypes.windll.user32
    found: List[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _enum(hwnd, _lparam):
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value
        if title.startswith("Pinglish"):
            found.append(int(hwnd))
        return True

    user32.EnumWindows(_enum, 0)
    return found


def _apply_native_window_icon() -> bool:
    """Replace the flet.exe icon on the title bar and taskbar."""
    icon_path = _window_icon_path()
    if not icon_path:
        return False
    big, small = _load_native_icons(icon_path)
    if not big:
        _log_launch(f"LoadImage failed for {icon_path}")
        return False

    user32 = ctypes.windll.user32
    user32.SendMessageW.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
    ]
    user32.SendMessageW.restype = wintypes.LPARAM
    set_class_long = user32.SetClassLongPtrW
    set_class_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
    set_class_long.restype = ctypes.c_void_p

    wm_seticon = 0x0080
    icon_small, icon_big = 0, 1
    gclp_hicon, gclp_hiconsm = -14, -34
    applied = False
    for hwnd in _finglish_window_handles():
        user32.SendMessageW(hwnd, wm_seticon, icon_big, big)
        user32.SendMessageW(hwnd, wm_seticon, icon_small, small)
        set_class_long(hwnd, gclp_hicon, big)
        set_class_long(hwnd, gclp_hiconsm, small)
        _set_taskbar_pin_identity(hwnd, icon_path)
        applied = True
    if applied:
        _log_launch(f"Native window icon applied from {icon_path}")
    return applied


# Taskbar pinning. A pinned window gets its name, icon and start command from
# these window properties. Without them Windows uses flet.exe's own file
# description, "Flet description", and a pin that starts bare flet.exe.
_PKEY_FMTID = "{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}"  # System.AppUserModel.*
_PKEY_RELAUNCH_COMMAND, _PKEY_RELAUNCH_ICON, _PKEY_RELAUNCH_NAME, _PKEY_APP_ID = 2, 3, 4, 5


class _Guid(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort),
                ("Data3", ctypes.c_ushort), ("Data4", ctypes.c_ubyte * 8)]


class _PropertyKey(ctypes.Structure):
    _fields_ = [("fmtid", _Guid), ("pid", ctypes.c_ulong)]


class _PropVariant(ctypes.Structure):
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                ("r3", ctypes.c_ushort), ("pwszVal", ctypes.c_wchar_p),
                ("pad", ctypes.c_ulonglong)]


def _guid(text: str) -> _Guid:
    guid = _Guid()
    ctypes.oledll.ole32.CLSIDFromString(ctypes.c_wchar_p(text), ctypes.byref(guid))
    return guid


def _pin_relaunch_command() -> str:
    """What a pinned icon runs: Pinglish.exe when installed, else the hidden launcher."""
    if FROZEN:
        return f'"{sys.executable}"'
    launcher = APP_DIR / "launch-hidden.vbs"
    windir = os.environ.get("SystemRoot", r"C:\Windows")
    if launcher.is_file():
        return f'"{Path(windir) / "System32" / "wscript.exe"}" "{launcher}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pythonw if pythonw.is_file() else sys.executable}" "{APP_DIR / "main.py"}"'


def _set_taskbar_pin_identity(hwnd: int, icon_path: str) -> bool:
    """Name the window "Pinglish" for pinning, with our icon and launcher."""
    try:
        ctypes.windll.ole32.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED
        iid = _guid("{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}")  # IPropertyStore
        store = ctypes.c_void_p()
        shell32 = ctypes.windll.shell32
        shell32.SHGetPropertyStoreForWindow.argtypes = [wintypes.HWND, ctypes.c_void_p, ctypes.c_void_p]
        hr = shell32.SHGetPropertyStoreForWindow(hwnd, ctypes.byref(iid), ctypes.byref(store))
        if hr != 0 or not store:
            return False
        vtbl = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0],
                           ctypes.POINTER(ctypes.c_void_p))
        proto = ctypes.WINFUNCTYPE
        release = proto(ctypes.c_ulong, ctypes.c_void_p)(vtbl[2])
        set_value = proto(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(vtbl[6])
        commit = proto(ctypes.c_long, ctypes.c_void_p)(vtbl[7])
        fmtid = _guid(_PKEY_FMTID)
        if PACKAGED:
            # The package already names the pin and starts the app through
            # Windows; a start command pointing into WindowsApps would fail.
            values = [(_PKEY_APP_ID, APP_USER_MODEL_ID)]
        else:
            values = [
                (_PKEY_RELAUNCH_COMMAND, _pin_relaunch_command()),
                (_PKEY_RELAUNCH_NAME, APP_NAME),
                (_PKEY_RELAUNCH_ICON, f"{icon_path},0"),
                (_PKEY_APP_ID, APP_USER_MODEL_ID),  # last: it switches the others on
            ]
        ok = True
        try:
            for pid, text in values:
                key = _PropertyKey(fmtid, pid)
                var = _PropVariant(vt=31, pwszVal=text)  # VT_LPWSTR
                ok = set_value(store, ctypes.byref(key), ctypes.byref(var)) == 0 and ok
            ok = commit(store) == 0 and ok
        finally:
            release(store)
        return ok
    except Exception as ex:
        _log_launch(f"Taskbar pin name not set: {ex}")
        return False


def _schedule_native_window_icon():
    """The Flet window appears a moment after main() returns. Retry until it exists."""

    def _worker():
        for _ in range(25):
            if _apply_native_window_icon():
                return
            time.sleep(0.2)
        _log_launch("Native window icon was not applied (Pinglish window not found)")

    threading.Thread(target=_worker, daemon=True).start()


# ----------------------------- Constants & Paths -----------------------------
APP_NAME = "Pinglish"
APP_VERSION = "1.09"
APP_DIR = RES_DIR      # read-only resources (assets/, launcher)
DATA_DIR = USER_DIR    # settings, log: data/ from source, %LOCALAPPDATA%\Pinglish installed
if FROZEN and FLET_CLIENT_DIR.is_dir():
    # Installed build: use the bundled Flet window, never download one.
    os.environ.setdefault("FLET_VIEW_PATH", str(FLET_CLIENT_DIR))

SETTINGS_FILE = DATA_DIR / "settings.json"

DEFAULT_HOTKEY = "ctrl+d"

# Vazirmatn is the Persian face used in Google Docs. The file is in assets/fonts.
PERSIAN_FONT = "Vazirmatn"
LATIN_FONT = look.UI_FONT

# UI palette: roles from look.py, so light and dark follow Windows
C_PRIMARY = ft.Colors.PRIMARY
C_PRIMARY_LIGHT = ft.Colors.PRIMARY_CONTAINER
C_ON_PRIMARY_LIGHT = ft.Colors.ON_PRIMARY_CONTAINER
C_ACCENT = ft.Colors.SECONDARY
C_CARD = ft.Colors.SURFACE_CONTAINER
C_FIELD = ft.Colors.SURFACE_CONTAINER_LOW
C_TEXT = ft.Colors.ON_SURFACE
C_MUTED = ft.Colors.ON_SURFACE_VARIANT
C_BORDER = ft.Colors.OUTLINE_VARIANT
C_CHIP_ACTIVE = ft.Colors.TERTIARY_CONTAINER
C_CHIP_BORDER_ACTIVE = ft.Colors.TERTIARY


PINGLISH_NOTE = "Persian in Latin letters"
ENGLISH_NOTE = "Shown in Persian and Pinglish"


def _build_word_slots(
    phrase: str,
    cutoff: int = 5,
    previous_slots: Optional[List[Dict]] = None,
) -> List[Dict]:
    """Build per-word slots. Reuses prior selected spellings when the Finglish token matches.

    A word keeps the spelling it had at its place in the text. A word that is new
    there takes the spelling of the same token elsewhere, but not one the user typed
    by hand ("own"), which may be meant for that one place only.
    """
    tokens = tokenize(phrase)
    before = previous_slots or []
    prev_by_token: Dict[str, str] = {
        slot["token"].lower(): slot["alternatives"][slot["selected_idx"]][0]
        for slot in before
        if not slot.get("own")
    }
    same_place: Dict[int, Dict] = {}
    for old, new, size in difflib.SequenceMatcher(
        None, [slot["token"].lower() for slot in before], [t[0].lower() for t in tokens], autojunk=False
    ).get_matching_blocks():
        same_place.update({new + i: before[old + i] for i in range(size)})

    slots = []
    for place, (token, punct, as_typed) in enumerate(tokens):
        prev = same_place.get(place)
        kept = {name: True for name in ("own", "dictated") if prev and prev.get(name)}
        chosen = prev["alternatives"][prev["selected_idx"]][0] if prev else None
        if as_typed:  # "Agents" stays in English, a number at the start stays a number
            shown = chosen if "own" in kept else token if token[0] in '"“”„' else persian_punctuation(token)
            slots.append(
                {
                    "token": token,
                    "punct": punct,
                    "alternatives": [(shown, 1.0)],
                    "selected_idx": 0,
                    "as_typed": True,
                    **kept,
                }
            )
            continue
        alternatives = convert_word(token, cutoff=cutoff)
        if not alternatives:
            alternatives = [(token, 0.0)]

        selected_idx = 0
        preferred = chosen or prev_by_token.get(token.lower())
        if preferred:
            for i, (persian, _score) in enumerate(alternatives):
                if persian == preferred:
                    selected_idx = i
                    break
            else:
                # Keep the user's preferred spelling even if not in engine list
                alternatives = [(preferred, 1.0)] + [
                    a for a in alternatives if a[0] != preferred
                ]
                selected_idx = 0

        slots.append(
            {
                "token": token,
                "punct": punct,
                "alternatives": alternatives,
                "selected_idx": selected_idx,
                **kept,
            }
        )
    return slots


def _persian_from_slots(slots: List[Dict]) -> str:
    # Slots keep the Latin marks typed in Pinglish Input; Persian text gets ؟ ، ؛
    return "".join(
        slot["alternatives"][slot["selected_idx"]][0] + persian_punctuation(slot["punct"])
        for slot in slots
    )


def _keep_names(persian: str, english: str) -> str:
    """Undo small changes the translator makes to names: Nafiseh came back as Nafishe."""
    names = re.findall(r"[A-Za-z]{4,}", persian)
    known = {name.lower() for name in names}
    for name in dict.fromkeys(names):
        words = re.findall(r"[A-Za-z]+", english)
        if any(word.lower().startswith(name.lower()) for word in words):
            continue
        others = {word.lower(): word for word in words if word.lower() not in known}
        close = difflib.get_close_matches(name.lower(), others, n=1, cutoff=0.75)
        if close:
            english = re.sub(rf"\b{others[close[0]]}\b", name, english)
    return english


def _slots_from_translation(persian: str) -> List[Dict]:
    """Translated Persian → word slots, so it is shown like converted text."""
    slots: List[Dict] = []

    def add(word: str, punct: str):
        slots.append(
            {
                "token": word,
                "punct": punct,
                "alternatives": [(word, 1.0)],
                "selected_idx": 0,
                "as_typed": True,
                "translated": True,
            }
        )

    for part, quoted in split_quoted(persian):
        if quoted:
            add(part, "")
            continue
        for lead, word, punct in re.findall(r"([^\w\s]*)(\w(?:\S*\w)?)?([^\w\s]*\s*)", part):
            if word:
                if lead:
                    add(lead, "")
                add(word, punct)
            elif lead or punct:
                if slots:  # the mark or space after a quoted term
                    slots[-1]["punct"] += lead + punct
                elif (lead + punct).strip():
                    add(lead + punct, "")
    return slots


# Spoken commands while dictating Persian. Recognition often writes نقطه for نخته,
# and sometimes نکته when that word ends the sentence.
_SPOKEN_PERIOD_WORD = re.compile(
    r"(?<![\u0600-\u06FF])(?:نخته|نقطه)(?![\u0600-\u06FF])"
)
_SPOKEN_PERIOD_AT_END = re.compile(r"(?:^|\s)نکته\s*$")
_SPOKEN_QUESTION = re.compile(
    r"(?<![\u0600-\u06FF])علامت[\u200c\s]*س[وؤ]ال(?![\u0600-\u06FF])"
)
_SPOKEN_EXCLAMATION = re.compile(
    r"(?<![\u0600-\u06FF])علامت[\u200c\s]*تعجب(?![\u0600-\u06FF])"
)
_SPOKEN_SPACE = re.compile(r"(?<![\u0600-\u06FF])فاصله(?![\u0600-\u06FF])")
_POINT_OF_VIEW = re.compile(r"نقطه[\u200c\s]*نظر")


def _apply_spoken_commands(text: str) -> str:
    """Turn spoken نخته, علامت سوال, علامت تعجب, and فاصله into . ? ! and a space."""
    if not text or not text.strip():
        return ""
    kept: List[str] = []

    def _hold(match: re.Match) -> str:
        kept.append(match.group(0))
        return f"\u0000{len(kept) - 1}\u0000"

    text = _POINT_OF_VIEW.sub(_hold, text.strip())
    text = _SPOKEN_QUESTION.sub("?", text)
    text = _SPOKEN_EXCLAMATION.sub("!", text)
    text = _SPOKEN_PERIOD_WORD.sub(".", text)
    text = _SPOKEN_PERIOD_AT_END.sub(".", text)
    text = _SPOKEN_SPACE.sub(" ", text)
    text = re.sub(r"\s+([.?!])", r"\1", text)
    text = re.sub(r"([.?!])(?=[^\s])", r"\1 ", text)
    text = re.sub(r"([.?!])\1+", r"\1", text)
    text = re.sub(r"[ \t]{2,}", " ", text).strip()
    for index, phrase in enumerate(kept):
        text = text.replace(f"\u0000{index}\u0000", phrase)
    return text


_TRAILING_PUNCT = re.compile(r"[.?!,;:؟،؛\"«»]+$")
_MARKS_ONLY = re.compile(r"^[.?!,;:…؟،؛\"«»]+$")


def _slots_from_dictation(text: str) -> List[Dict]:
    """Persian speech → word slots, each with its Pinglish as the token.

    The heard Persian word is the one shown. The token is its Pinglish, which is
    written into Pinglish Input. When typing continues there, _build_word_slots
    keeps each dictated word's Persian through previous_slots.

    A spoken mark (علامت سوال → ?) belongs to the word before it. When a pause
    made it a phrase of its own, the first slot is {"lead_punct": "?"}, and
    _show_live_persian attaches it to the last word already written. As a word
    of its own it stayed an English "?"; as punctuation it is shown as ؟.
    """
    # Quotes in Pinglish Input mean "keep in English", so heard ones are left out.
    text = re.sub(r'[«»"“”„]', "", text or "")
    parts = [part for part in english_terms(_apply_spoken_commands(text)).split() if part]
    slots = []
    lead = ""
    for part in parts:
        if _MARKS_ONLY.match(part):
            mark = to_finglish(part)  # ؟ → ?, shown again as ؟ in Persian Output
            if slots:
                slots[-1]["punct"] = slots[-1]["punct"].rstrip() + mark
            else:
                lead += mark
            continue
        latin = to_finglish(part)
        tokens = tokenize(latin)
        persian = _TRAILING_PUNCT.sub("", part) or part
        if len(tokens) == 1 and not tokens[0][2] and latin.startswith(tokens[0][0]):
            token, punct = tokens[0][0], tokens[0][1].strip()
            others = [a for a in convert_word(token, cutoff=5) if a[0] != persian]
        else:  # digits or Latin text: keep as heard
            token, punct, others = latin or part, "", []
        slots.append(
            {
                "token": token,
                "punct": punct,
                "alternatives": [(persian, 1.0)] + others,
                "selected_idx": 0,
                "dictated": True,
            }
        )
    for slot in slots[:-1]:
        slot["punct"] += " "
    if lead:
        slots.insert(0, {"lead_punct": lead})
    return slots

# ----------------------------- Silent launch helpers (for pythonw + VBS desktop shortcut) -----------------------------
def _show_error_box(message: str, title: str = "Pinglish - Fehler"):
    """Show a Windows message box for silent launch errors (pythonw + VBS)."""
    try:
        ctypes.windll.user32.MessageBoxW(0, str(message), title, 0x10)  # MB_OK | MB_ICONERROR
    except Exception:
        pass  # last resort

def _log_launch(msg: str):
    """Append to a log file so we can debug hidden launches."""
    try:
        log_path = DATA_DIR / "finglish_launch.log"
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {msg}\n")
    except Exception:
        pass

_log_launch("Module top-level code executed successfully (imports + constants + helpers ok)")

# ----------------------------- Persistence -----------------------------
@dataclass
class Settings:
    hotkey: str = DEFAULT_HOTKEY
    live_conversion: bool = True
    auto_copy_on_convert: bool = False
    window_width: int = look.START_WINDOW[0]
    window_height: int = look.START_WINDOW[1]

    def save(self):
        try:
            SETTINGS_FILE.write_text(json.dumps(self.__dict__, indent=2), encoding="utf-8")
        except Exception:
            pass

    @classmethod
    def load(cls) -> "Settings":
        settings = cls()
        if SETTINGS_FILE.exists():
            try:
                data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
                settings = cls(**{**cls().__dict__, **data})
            except Exception:
                pass
        # A size saved while the window was hidden (e.g. 160 x 28) is not real.
        if settings.window_width < look.MIN_WINDOW[0] or settings.window_height < look.MIN_WINDOW[1]:
            settings.window_width, settings.window_height = cls().window_width, cls().window_height
        # Live convert is the app's main job, so every launch starts with it on.
        # Switching it off lasts until the app restarts.
        settings.live_conversion = True
        return settings


# ----------------------------- Tray Icon (pystray) -----------------------------
_tray_icon = None
_tray_thread = None


def create_tray_image() -> Image.Image:
    """Load the polished tray icon asset (falls back to a minimal glyph if missing)."""
    tray_path = APP_DIR / "assets" / "icon_tray.png"
    if tray_path.exists():
        return Image.open(tray_path).convert("RGBA")

    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, size - 4, size - 4], fill=(37, 99, 235, 255))
    try:
        from PIL import ImageFont

        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 30)
    except Exception:
        font = ImageFont.load_default()
    text = "ف"
    bbox = draw.textbbox((0, 0), text, font=font)
    x = (size - (bbox[2] - bbox[0])) // 2 - bbox[0]
    y = (size - (bbox[3] - bbox[1])) // 2 - bbox[1]
    draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)
    return img


def run_tray(page: ft.Page, shutdown_app):
    """Run pystray icon in a background thread. Controls the Flet window."""
    global _tray_icon

    def on_show(icon, item):
        try:
            _show_window_from_tray(page, "tray menu")
        except Exception as ex:
            print("Tray show focus error:", ex)

    def on_hide(icon, item):
        print("DEBUG: Hiding window via tray menu")
        _hide_window_to_tray(page, "tray 'Hide'")

    def on_convert_clip(icon, item):
        # Run on main thread via page.run_thread or just do it and update
        def do_convert():
            try:
                text = pyperclip.paste() or ""
                if text.strip():
                    persian = convert(text)
                    pyperclip.copy(persian)
                    # Brief toast-like feedback by temporarily changing title
                    old_title = page.title
                    page.title = f"{APP_NAME} - Clipboard converted!"
                    page.update()
                    time.sleep(1.2)
                    page.title = old_title
                    page.update()
            except Exception as ex:
                print("Tray convert error:", ex)

        threading.Thread(target=do_convert, daemon=True).start()

    def on_quit(icon, item):
        # User explicitly chose to fully exit from the tray menu.
        page.run_thread(shutdown_app)

    icon_image = create_tray_image()
    menu = pystray.Menu(
        pystray.MenuItem("Pinglish öffnen / fokussieren  (Strg + D)", on_show, default=True),
        pystray.MenuItem("Fenster ausblenden (im Tray lassen)", on_hide),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Convert Clipboard (Pinglish → Persian)", on_convert_clip),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit  (Strg+Shift+Q)", on_quit),
    )

    _tray_icon = pystray.Icon(APP_NAME, icon_image, f"{APP_NAME} – Strg+D (läuft im Hintergrund)", menu)
    _tray_icon.run()


# ----------------------------- Main Flet App -----------------------------
def main(page: ft.Page):
    _log_launch("main() entered - configuring window")
    print("DEBUG: main() started, setting up Flet window...")

    # Load settings first (must exist before any settings.* use)
    settings = Settings.load()

    # Force the hotkey to Strg+D (ctrl+d) even if old settings.json has a previous combo
    if settings.hotkey != "ctrl+d":
        settings.hotkey = "ctrl+d"

    # The size from last time, but never larger than this screen.
    window_width, window_height = look.window_size((settings.window_width, settings.window_height))
    settings.save()

    page.title = f"{APP_NAME} — Offline Pinglish to Persian"
    page.window.title_bar_hidden = False
    page.window.width = window_width
    page.window.height = window_height
    page.window.min_width = look.MIN_WINDOW[0]
    page.window.min_height = look.MIN_WINDOW[1]
    page.window.skip_task_bar = False
    page.window.minimized = False
    page.window.visible = True
    page.window.prevent_close = True
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.padding = 0
    # Path is relative to assets_dir. One variable file covers regular and bold.
    page.fonts = {PERSIAN_FONT: "/fonts/Vazirmatn-Variable.ttf"}
    _log_launch("Persian font: Vazirmatn")

    page.theme = look.theme(look.LIGHT)
    page.dark_theme = look.theme(look.DARK)
    _log_launch("Basic window properties set")
    print("DEBUG: Window properties set.")

    # Do not assign page.window.icon. On this Flet build that call asks
    # flet.exe to load the icon and the window then keeps the Flet logo,
    # or the client exits. The real icon is painted onto the window below.

    # ---------------- State ----------------
    current_persian = ""
    last_input_text = ""
    word_slots: List[Dict] = []
    selected_slot_index: Optional[int] = None  # which Persian word is being corrected
    mic_stop = threading.Event()
    mic_listening = False
    draft_len = 0
    draft_input = ""  # Pinglish of the unfinished spoken phrase, at the end of the input
    _esc_stop_hotkey = None
    mic_ui = threading.Lock()
    # The box typed in last decides what Persian Output shows.
    source = "pinglish"  # or "english"
    pinglish_slots: List[Dict] = []  # kept while the English box is in use
    english_job = 0     # number of the newest English → Persian request
    meaning_job = 0     # number of the newest Persian → English request
    meaning_for: Optional[str] = ""  # Persian text the English meaning belongs to
    online = translate_online.load_config()

    # ---------------- UI Components ----------------
    # Wide window:   Pinglish Input | English Input
    #                Persian Output | Suggested Alternatives
    # Narrow window: the same four cards, one below the other
    text_sizes: Dict[str, int] = {name: look.fluid(name, page.width or 1280) for name in look.SIZES}
    sized: List[Tuple[object, str]] = []  # controls whose text follows the window width

    def label(value: str, name: str = "body", **more) -> ft.Text:
        text = ft.Text(value, size=text_sizes[name], **more)
        sized.append((text, name))
        return text

    pinglish_note = label(PINGLISH_NOTE, "small", color=C_MUTED, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)
    input_field = ft.TextField(
        hint_text="Type Pinglish, e.g. salam chetori?",
        multiline=True,
        min_lines=5,
        max_lines=8,
        text_size=text_sizes["input"],
        text_style=ft.TextStyle(font_family=LATIN_FONT, color=C_TEXT, height=1.5),
        hint_style=ft.TextStyle(color=C_MUTED),
        on_change=lambda e: on_input_change(e.control.value),
        autofocus=True,
        border=ft.InputBorder.NONE,
        content_padding=ft.Padding(left=0, right=0, top=0, bottom=0),
        cursor_color=C_PRIMARY,
        selection_color=ft.Colors.with_opacity(0.18, C_PRIMARY),
    )
    page.input_field = input_field

    english_note = label(ENGLISH_NOTE, "small", color=C_MUTED, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)
    english_field = ft.TextField(
        hint_text="Type English, e.g. How are you today?",
        multiline=True,
        min_lines=5,
        max_lines=8,
        text_size=text_sizes["input"],
        text_style=ft.TextStyle(font_family=LATIN_FONT, color=C_TEXT, height=1.5),
        hint_style=ft.TextStyle(color=C_MUTED),
        on_change=lambda e: on_english_change(e.control.value),
        border=ft.InputBorder.NONE,
        content_padding=ft.Padding(left=0, right=0, top=0, bottom=0),
        cursor_color=C_PRIMARY,
        selection_color=ft.Colors.with_opacity(0.18, C_PRIMARY),
    )

    # --- MIDDLE: Suggested Alternatives (NO alternatives live here until a click) ---
    sa_hint = label("Click a word in Persian Output to see its other spellings here.", color=C_MUTED)
    sa_finglish = label("", "input", style=ft.TextStyle(font_family_fallback=[PERSIAN_FONT]), font_family=LATIN_FONT, color=C_ON_PRIMARY_LIGHT, weight=ft.FontWeight.W_600)
    sa_arrow = ft.Icon(ft.Icons.ARROW_FORWARD, size=18, color=C_MUTED, visible=False)
    sa_current = label("", "persian", font_family=PERSIAN_FONT, color=C_TEXT, weight=ft.FontWeight.W_700, rtl=True)

    sa_dropdown = ft.Dropdown(
        label="Choose correct spelling",
        hint_text="Open and pick the correct Persian word",
        options=[],
        expand=True,
        text_size=18,
        text_style=ft.TextStyle(font_family=PERSIAN_FONT, size=18, color=C_TEXT),
        border_color=ft.Colors.OUTLINE,
        focused_border_color=C_PRIMARY,
        border_radius=10,
        filled=True,
        fill_color=C_FIELD,
        visible=False,
        on_select=lambda e: on_alt_dropdown_select(e),
    )

    sa_own_field = ft.TextField(
        label="Or type your own",
        hint_text="Persian or English",
        expand=True,
        text_size=18,
        text_style=ft.TextStyle(font_family=PERSIAN_FONT, color=C_TEXT),
        hint_style=ft.TextStyle(color=C_MUTED),
        border_color=ft.Colors.OUTLINE,
        focused_border_color=C_PRIMARY,
        border_radius=10,
        filled=True,
        fill_color=C_FIELD,
        cursor_color=C_PRIMARY,
        on_submit=lambda e: apply_own_word(),
    )
    sa_own_btn = ft.IconButton(
        icon=ft.Icons.CHECK,
        icon_color=ft.Colors.ON_PRIMARY,
        bgcolor=C_PRIMARY,
        tooltip="Use this word (Enter)",
        on_click=lambda e: apply_own_word(),
    )

    sa_clear_btn = ft.TextButton(
        "Clear selection",
        icon=ft.Icons.CLOSE,
        visible=False,
        on_click=lambda e: clear_word_selection(),
        style=ft.ButtonStyle(color=C_MUTED),
    )

    sa_active_row = ft.Column(
        [
            ft.Row(
                [
                    ft.Container(
                        content=sa_finglish,
                        padding=ft.Padding(left=12, right=12, top=6, bottom=6),
                        bgcolor=C_PRIMARY_LIGHT,
                        border_radius=8,
                        visible=False,
                        data="sa_finglish_box",
                    ),
                    sa_arrow,
                    sa_current,
                ],
                spacing=12,
                wrap=True,
                run_spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Row([sa_dropdown]),
            ft.Row([sa_own_field, sa_own_btn], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            sa_clear_btn,
        ],
        spacing=12,
        tight=True,
        visible=False,
    )
    # Keep a direct ref to the finglish chip container for visibility
    sa_finglish_box = sa_active_row.controls[0].controls[0]

    # --- BOTTOM: Persian Output — converted words only (clickable sentence) ---
    persian_empty = label("Your Persian text appears here", "input", color=C_MUTED)

    # Sentence is a row of clickable words that LOOK like normal text (not suggestion chips)
    persian_sentence_row = ft.Row(
        controls=[],
        wrap=True,
        spacing=2,
        run_spacing=6,
        rtl=True,
        alignment=ft.MainAxisAlignment.START,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    # Grows with the sentence. The whole page scrolls when it gets long.
    persian_output_host = ft.Container(content=persian_empty, expand=True)
    output_height = ft.Container(width=0)  # an empty strip that keeps a smallest height
    persian_output_box = ft.Container(
        content=ft.Row(
            [output_height, persian_output_host],
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
        padding=ft.Padding(left=16, right=16, top=14, bottom=14),
        bgcolor=C_FIELD,
        border_radius=12,
    )

    status_text = label("Ready. Type, paste or speak.", "small", style=ft.TextStyle(font_family_fallback=[PERSIAN_FONT]), color=C_MUTED, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS, expand=True)

    # ---------------- Core Logic ----------------
    def sync_output_from_slots():
        nonlocal current_persian
        current_persian = _persian_from_slots(word_slots)

    def _slot_persian(slot: Dict) -> str:
        alts = slot.get("alternatives") or []
        if not alts:
            return slot.get("token", "")
        idx = slot.get("selected_idx", 0)
        if idx < 0 or idx >= len(alts):
            idx = 0
        return alts[idx][0]

    def make_word_click_handler(slot_index: int):
        """Click a word in Persian Output → load ONLY that word into Suggested Alternatives."""
        def handler(_):
            nonlocal selected_slot_index
            selected_slot_index = slot_index
            sa_own_field.value = ""
            render_persian_output()
            render_suggested_alternatives()
            slot = word_slots[slot_index]
            word = _slot_persian(slot)
            n = len(slot.get("alternatives") or [])
            status_text.value = (
                f"«{word}» is your own word"
                if slot.get("own")
                else f"«{word}» was translated from English. Type your own word to replace it."
                if slot.get("translated")
                else f"«{word}» stays as typed. Type your own word to replace it."
                if slot.get("as_typed")
                else f"Selected «{word}». Pick another spelling or type your own."
                if n > 1
                else f"Selected «{word}». Type your own word to replace it."
            )
            page.update()

        return handler

    def render_persian_output():
        """Persian Output = converted sentence only (clickable words, not suggestion chips)."""
        sync_output_from_slots()
        out_font = text_sizes["persian"]

        if not word_slots:
            persian_output_host.content = persian_empty
            return

        words = []
        for idx, slot in enumerate(word_slots):
            persian_word = _slot_persian(slot)
            punct = slot.get("punct") or ""
            is_selected = selected_slot_index == idx

            # Looks like normal sentence text; mild highlight only when selected
            words.append(
                ft.Container(
                    content=ft.Text(
                        persian_word,
                        size=out_font,
                        font_family=PERSIAN_FONT,
                        color=ft.Colors.ON_TERTIARY_CONTAINER if is_selected else C_TEXT,
                        weight=ft.FontWeight.W_700 if is_selected else ft.FontWeight.W_500,
                    ),
                    padding=ft.Padding(left=4, right=4, top=2, bottom=2),
                    border_radius=6,
                    bgcolor=C_CHIP_ACTIVE if is_selected else ft.Colors.TRANSPARENT,
                    border=ft.Border.all(
                        2 if is_selected else 0,
                        C_CHIP_BORDER_ACTIVE if is_selected else ft.Colors.TRANSPARENT,
                    ),
                    on_click=make_word_click_handler(idx),
                    ink=True,
                    tooltip=(
                        "Your own word"
                        if slot.get("own")
                        else "Translated from English"
                        if slot.get("translated")
                        else "Stays as typed"
                        if slot.get("as_typed")
                        else f"Click to correct this word ({slot['token']})"
                    ),
                )
            )
            # Keep punctuation / spacing after the word for natural reading
            if punct:
                words.append(
                    ft.Text(
                        persian_punctuation(punct) if not punct.isspace() else " ",
                        size=out_font,
                        font_family=PERSIAN_FONT,
                        color=C_TEXT,
                    )
                )
            else:
                words.append(ft.Text(" ", size=out_font))

        persian_sentence_row.controls.clear()
        persian_sentence_row.controls.extend(words)

        persian_output_host.content = persian_sentence_row

    def render_suggested_alternatives():
        """
        Suggested Alternatives middle section:
        - empty hint by default
        - after a word click: ONLY that word + dropdown of alternatives + a field for an own word
        - choosing or typing one updates Persian Output
        """
        idle = (
            selected_slot_index is None
            or not word_slots
            or selected_slot_index >= len(word_slots)
        )
        if idle:
            sa_hint.visible = True
            sa_active_row.visible = False
            sa_finglish_box.visible = False
            sa_arrow.visible = False
            sa_current.visible = False
            sa_dropdown.visible = False
            sa_dropdown.options = []
            sa_dropdown.value = None
            sa_clear_btn.visible = False
            return

        slot = word_slots[selected_slot_index]
        alts = slot.get("alternatives") or []
        selected = slot.get("selected_idx", 0)
        if selected < 0 or selected >= len(alts):
            selected = 0
        current = alts[selected][0] if alts else slot["token"]

        sa_hint.visible = False
        sa_active_row.visible = True
        sa_finglish_box.visible = True
        sa_finglish.value = slot["token"]
        sa_arrow.visible = True
        sa_current.visible = True
        sa_current.value = current
        sa_clear_btn.visible = True

        sa_dropdown.visible = len(alts) > 1
        sa_dropdown.options = [
            ft.DropdownOption(
                key=str(i), text=p,
                style=ft.ButtonStyle(color=C_TEXT, text_style=ft.TextStyle(font_family=PERSIAN_FONT, size=18)),
            )
            for i, (p, _s) in enumerate(alts)
        ]
        sa_dropdown.value = str(selected)

    def render_output():
        render_persian_output()
        render_suggested_alternatives()
        update_meaning()

    # ---------------- Translation ----------------
    def _in_background(delay: float, work):
        timer = threading.Timer(delay, work)
        timer.daemon = True
        timer.start()

    def set_source(new: str):
        """Switch between the Pinglish and the English box.

        The box in use fills the other one: English text is shown as Pinglish, and
        typed or spoken Persian is shown in English.
        """
        nonlocal source, word_slots, pinglish_slots, selected_slot_index
        nonlocal draft_len, draft_input, english_job, meaning_job, meaning_for
        if new == source:
            return
        pinglish_note.value = PINGLISH_NOTE if new == "pinglish" else "How to write it in Pinglish"
        if new == "english":
            pinglish_slots = word_slots
            word_slots = []
        else:
            word_slots = pinglish_slots
        source = new
        selected_slot_index = None
        draft_len = 0
        draft_input = ""
        english_job += 1  # an answer still on its way is no longer wanted
        meaning_job += 1
        meaning_for = None
        english_note.value = ENGLISH_NOTE

    def on_english_change(value: str):
        set_source("english")
        if settings.live_conversion:
            translate_english(value or "")
        else:
            page.update()

    def show_as_pinglish(persian: str):
        """Write translated Persian into Pinglish Input, so people see how to type and say it."""
        nonlocal pinglish_slots
        try:
            text, words = sentence_to_pinglish(persian)
            # Each Pinglish word keeps its Persian word when the box is edited later.
            known = [
                {"token": token, "alternatives": [(word, 1.0)], "selected_idx": 0} for token, word in words.items()
            ]
            # Words in Latin letters stay as they are too.
            known += [
                {"token": word, "alternatives": [(word, 1.0)], "selected_idx": 0}
                for word in set(re.findall(r"[A-Za-z']+", persian)) - set(words)
            ]
            pinglish_slots = _build_word_slots(text, previous_slots=known)
        except Exception as ex:  # the translation itself is still fine
            _log_launch(f"Pinglish for the translation failed: {type(ex).__name__}: {ex}")
            text, pinglish_slots = "", []
        input_field.value = text

    def translate_english(text: str, wait: bool = True):
        """English → Persian Output, after a short pause in typing."""
        nonlocal english_job, word_slots, current_persian, selected_slot_index, last_input_text
        english_job += 1
        job = english_job
        if not text.strip():
            show_as_pinglish("")
            word_slots = []
            current_persian = ""
            selected_slot_index = None
            render_output()
            page.update()
            return
        config = dict(online)
        service = config["service"]

        def show(persian: str, note: str):
            nonlocal word_slots, selected_slot_index, last_input_text
            if job != english_job or source != "english":
                return
            word_slots = _slots_from_translation(persian)
            show_as_pinglish(persian)
            selected_slot_index = None
            last_input_text = text
            render_output()
            if settings.auto_copy_on_convert:
                pyperclip.copy(current_persian)
            status_text.value = note
            page.update()

        def fail(note: str):
            if job == english_job:
                status_text.value = note
                page.update()

        def work():
            if job != english_job:
                return  # more was typed meanwhile
            problem = ""
            try:
                if service != translate_online.OFFLINE:
                    try:
                        persian = translator.translate(text, "en", "fa", translate_online.engine(config))
                        _on_ui(show, persian, f"Translated by {translate_online.NAMES[service]}")
                        return
                    except (translator.TranslationError, KeyError, IndexError, TypeError) as ex:
                        problem = str(ex) if isinstance(ex, translator.TranslationError) else (
                            f"{translate_online.NAMES[service]} sent an unexpected answer")
                        _log_launch(f"Online translation failed: {problem}")
                persian = translator.translate(text, "en", "fa")
                _on_ui(show, persian, (f"{problem}. " if problem else "") + "Translated offline on this PC")
            except translator.TranslationError as ex:
                _on_ui(fail, str(ex))
            except Exception as ex:
                _log_launch(f"Translation failed: {type(ex).__name__}: {ex}")
                _on_ui(fail, "Translation failed. Try again.")

        # Online services count every character sent, so wait for a longer pause.
        _in_background((0.25 if service == translate_online.OFFLINE else 0.9) if wait else 0, work)

    def update_meaning():
        """Pinglish and spoken text → its English meaning in the English box. Always made on this PC."""
        nonlocal meaning_job, meaning_for
        if source != "pinglish" or current_persian == meaning_for:
            return
        meaning_for = current_persian
        # Speech has no marks, so sentence ends are worked out for the translation.
        persian = punctuate(_persian_from_slots(
            [dict(slot, punct=PAUSE + slot["punct"]) if slot.get("pause") else slot for slot in word_slots]
        ))
        meaning_job += 1
        job = meaning_job
        if not persian.strip() or not translator.available("fa", "en"):
            english_field.value = ""
            english_note.value = ENGLISH_NOTE
            return

        def show(english: str):
            if job != meaning_job:
                return
            english_field.value = english
            english_note.value = "What it means in English"
            page.update()

        def work():
            if job != meaning_job:
                return
            try:
                english = _keep_names(persian, translator.translate(persian, "fa", "en"))
            except Exception as ex:
                _log_launch(f"English meaning failed: {type(ex).__name__}: {ex}")
                english = ""
            _on_ui(show, english)

        _in_background(0.3, work)

    def on_copy_english(_):
        if (english_field.value or "").strip():
            pyperclip.copy(english_field.value)
            status_text.value = "English text copied to clipboard"
            page.update()

    def on_open_google(_):
        """Open the Google Translate website with the current text."""
        if source == "english":
            text, pair = english_field.value or "", ("en", "fa")
        else:
            text, pair = current_persian, ("fa", "en")
        webbrowser.open(translate_online.google_page(text.strip(), *pair))
        status_text.value = "Opened Google Translate in your browser"
        page.update()

    def on_translation_settings(_):
        choice = ft.RadioGroup(
            value=online["service"],
            content=ft.Column(
                [
                    ft.Radio(value=translate_online.OFFLINE, label="Offline on this PC (nothing is sent)"),
                    ft.Radio(value=translate_online.GOOGLE, label="Google Translate, with my own Google Cloud key"),
                    ft.Radio(value=translate_online.MICROSOFT, label="Microsoft Translator, with my own Azure key"),
                ],
                tight=True,
                spacing=0,
            ),
        )
        google_key = ft.TextField(
            label="Google Cloud key", value=online["google_key"], password=True, can_reveal_password=True, border_color=ft.Colors.OUTLINE)
        microsoft_key = ft.TextField(
            label="Microsoft key", value=online["microsoft_key"], password=True, can_reveal_password=True, border_color=ft.Colors.OUTLINE)
        microsoft_region = ft.TextField(
            label="Microsoft region, e.g. westeurope", value=online["microsoft_region"],
            border_color=ft.Colors.OUTLINE)
        problem = ft.Text("", size=12, color=ft.Colors.ERROR)

        def save(_):
            new = {
                "service": choice.value or translate_online.OFFLINE,
                "google_key": (google_key.value or "").strip(),
                "microsoft_key": (microsoft_key.value or "").strip(),
                "microsoft_region": (microsoft_region.value or "").strip(),
            }
            if new["service"] != translate_online.OFFLINE and not new[f"{new['service']}_key"]:
                problem.value = f"Enter your key for {translate_online.NAMES[new['service']]} first."
                page.update()
                return
            try:
                translate_online.save_config(new)
            except OSError as ex:
                problem.value = f"Could not save: {ex}"
                page.update()
                return
            online.update(new)
            page.pop_dialog()
            show_service()
            status_text.value = f"English box: {translate_online.NAMES[new['service']]}"
            if source == "english":
                translate_english(english_field.value or "", wait=False)
            page.update()

        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Translate English with", size=18),
                scrollable=True,
                content=ft.Column(
                    [
                        choice,
                        google_key,
                        microsoft_key,
                        microsoft_region,
                        ft.Text(
                            "Online services usually translate better. The text in the English box is then "
                            "sent to Google or Microsoft, and long use can cost money on your account. "
                            "Keys are saved on this PC only.",
                            size=12,
                            color=C_MUTED,
                        ),
                        problem,
                    ],
                    tight=True,
                    width=min(460, max(240, (page.width or 1280) - 130)),
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    spacing=10,
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                    ft.FilledButton("Save", on_click=save),
                ],
            )
        )

    def apply_alternative_as_correct(alt_index: int):
        """Dropdown choice becomes the correct word in Persian Output."""
        if selected_slot_index is None or selected_slot_index >= len(word_slots):
            return
        slot = word_slots[selected_slot_index]
        if slot.get("as_typed") and not slot.get("own"):
            return
        alts = list(slot.get("alternatives") or [])
        if alt_index < 0 or alt_index >= len(alts):
            return

        # Among a misheard word's choices may be the one typed by hand, see below.
        remember = not slot.get("as_typed") and not (slot.get("own") and slot.get("dictated"))
        use_word(slot, alts[alt_index][0], remember)

    def apply_own_word():
        """The word typed by hand, in Persian or English, replaces the selected one."""
        if selected_slot_index is None or selected_slot_index >= len(word_slots):
            return
        typed = " ".join((sa_own_field.value or "").split())
        if not typed:
            status_text.value = "Type a word first, in Persian or English"
            page.update()
            return
        slot = word_slots[selected_slot_index]
        slot["own"] = True
        sa_own_field.value = ""
        # A misheard word says nothing about how the user types it: remembering
        # "ya" → "AI" from speech would spoil every later "ya".
        remember = not slot.get("dictated") and not slot.get("as_typed")
        use_word(slot, typed, remember)

    def use_word(slot: Dict, chosen: str, remember: bool):
        """Show the chosen word in Persian Output, first in the slot's list."""
        slot["alternatives"] = [(chosen, 1.0)] + [a for a in slot["alternatives"] if a[0] != chosen]
        slot["selected_idx"] = 0
        if remember:
            apply_user_correction(slot["token"], chosen)

        sync_output_from_slots()
        if source == "english":
            show_as_pinglish(current_persian)
        render_output()
        status_text.value = f"Changed to «{chosen}»" + (
            f". «{slot['token']}» gives this word from now on." if remember else " in this text."
        )
        if settings.auto_copy_on_convert:
            pyperclip.copy(current_persian)
            status_text.value += "  ·  copied"
        page.update()

    def on_alt_dropdown_select(e):
        raw = getattr(e.control, "value", None)
        if raw is None:
            raw = getattr(e, "data", None)
        if raw is None:
            return
        try:
            apply_alternative_as_correct(int(raw))
        except (TypeError, ValueError):
            return

    def clear_word_selection():
        nonlocal selected_slot_index
        selected_slot_index = None
        render_output()
        status_text.value = "Selection cleared — click a word in Persian Output"
        page.update()

    def perform_conversion(text: str, from_user: bool = True):
        nonlocal current_persian, last_input_text, word_slots, selected_slot_index, draft_len, draft_input
        set_source("pinglish")
        draft_len = 0
        draft_input = ""
        try:
            if not text or not text.strip():
                current_persian = ""
                word_slots = []
                selected_slot_index = None
                render_output()
                page.update()
                return

            last_input_text = text
            prev_token = None
            if selected_slot_index is not None and selected_slot_index < len(word_slots):
                prev_token = word_slots[selected_slot_index]["token"]

            word_slots = _build_word_slots(text, previous_slots=word_slots)
            sync_output_from_slots()

            if prev_token is not None and selected_slot_index is not None:
                if (
                    selected_slot_index >= len(word_slots)
                    or word_slots[selected_slot_index]["token"].lower() != prev_token.lower()
                ):
                    selected_slot_index = None

            render_output()

            if settings.auto_copy_on_convert:
                pyperclip.copy(current_persian)

            n_words = len(word_slots)
            status_text.value = (
                f"Converted {n_words} {'word' if n_words == 1 else 'words'}. Click a wrong word in Persian Output to correct it."
                if from_user
                else f"Converted {n_words} words"
            )
            page.update()
        except Exception as ex:
            _log_launch(f"perform_conversion error: {ex}")
            status_text.value = f"Conversion error: {ex}"
            try:
                current_persian = convert(text or "")
                persian_output_host.content = ft.Text(
                    current_persian or "(empty)",
                    size=22,
                    font_family=PERSIAN_FONT,
                    color=C_TEXT,
                    text_align=ft.TextAlign.RIGHT,
                    rtl=True,
                    selectable=True,
                )
            except Exception as ex2:
                persian_output_host.content = ft.Text(
                    f"(conversion failed: {ex2})",
                    size=16,
                    color=ft.Colors.ERROR,
                )
            page.update()

    def on_input_change(value: str):
        if not settings.live_conversion:
            set_source("pinglish")
            page.update()
            return
        perform_conversion(value or "", from_user=True)

    def _show_live_persian(text: str, commit: bool, new_slots: Optional[List[Dict]] = None) -> bool:
        """Update Persian Output and Pinglish Input while the microphone stays open.

        Speech continues what is already there, typed or spoken: the Persian goes
        to the end of Persian Output and its Pinglish to the end of Pinglish Input.
        A commit keeps the phrase. A partial replaces only the unfinished tail.
        """
        nonlocal word_slots, selected_slot_index, draft_len, draft_input, last_input_text
        if new_slots is None:
            new_slots = _slots_from_dictation(text) if text and text.strip() else []
        lead = ""
        if new_slots and "lead_punct" in new_slots[0]:
            lead = new_slots[0]["lead_punct"]
            new_slots = new_slots[1:]
        if not new_slots and not lead:
            if commit:
                draft_len = 0
                draft_input = ""
            return False
        set_source("pinglish")  # speech continues the Pinglish text
        if draft_len:
            if selected_slot_index is not None and selected_slot_index >= len(word_slots) - draft_len:
                selected_slot_index = None
            word_slots = word_slots[:-draft_len]
            draft_len = 0
        base = input_field.value or ""
        if draft_input and base.endswith(draft_input):
            base = base[: -len(draft_input)]
        draft_input = ""
        # A mark said after a pause ends the previous word: "gerooneh?" and ؟.
        # Only on commit, so a partial cannot add it twice.
        if lead and commit:
            if word_slots:
                word_slots[-1]["punct"] = word_slots[-1]["punct"].rstrip() + lead
            if base.strip():
                base = base.rstrip() + lead
        if word_slots and new_slots and not word_slots[-1]["punct"][-1:].isspace():
            word_slots[-1]["punct"] += " "
        word_slots.extend(new_slots)
        addition = "".join(slot["token"] + slot["punct"] for slot in new_slots)
        sep = "" if not base or base[-1].isspace() or not addition else " "
        input_field.value = base + sep + addition
        last_input_text = input_field.value
        end = len(input_field.value)
        input_field.selection = ft.TextSelection(base_offset=end, extent_offset=end)
        if commit:
            if new_slots:
                word_slots[-1]["pause"] = True
        else:
            draft_len = len(new_slots)
            draft_input = sep + addition
        render_output()
        if commit and settings.auto_copy_on_convert and current_persian:
            pyperclip.copy(current_persian)
        return True

    def _set_mic_listening(listening: bool):
        mic_btn.icon = ft.Icons.STOP if listening else ft.Icons.MIC
        mic_btn.icon_color = ft.Colors.ON_ERROR if listening else ft.Colors.ON_PRIMARY
        mic_btn.bgcolor = ft.Colors.ERROR if listening else C_PRIMARY
        mic_btn.tooltip = (
            "Stop listening. Esc also stops."
            if listening
            else "Speak Persian. The text appears as you talk. Esc stops."
        )

    def _bind_escape_stop(active: bool):
        """Esc stops the mic from any window, only while it is listening."""
        nonlocal _esc_stop_hotkey
        if _esc_stop_hotkey is not None:
            try:
                keyboard.remove_hotkey(_esc_stop_hotkey)
            except Exception:
                pass
            _esc_stop_hotkey = None
        if not active:
            return
        try:
            _esc_stop_hotkey = keyboard.add_hotkey(
                "esc",
                lambda: _on_ui(_stop_mic_from_key),
                suppress=False,
            )
        except Exception as ex:
            _log_launch(f"Escape stop shortcut failed: {ex}")

    def _on_ui(fn, *args):
        """Run fn on Flet's event loop thread.

        page.update() called from a plain thread queues the patch on an asyncio
        queue without waking the loop, so the window only redraws on the next
        mouse or keyboard event. run_task wakes the loop, and posts run in order.
        """

        async def _run():
            fn(*args)

        try:
            page.run_task(_run)
        except Exception as ex:  # loop already closed while quitting
            _log_launch(f"UI post failed: {ex}")

    def _stop_mic_from_key():
        if mic_listening:
            on_mic_click(None)

    def _finish_mic(error: Optional[str], wrote: bool, note: str = ""):
        nonlocal mic_listening, draft_len, draft_input
        with mic_ui:
            mic_listening = False
            draft_len = 0
            draft_input = ""
            _bind_escape_stop(False)
            _set_mic_listening(False)
            if error:
                status_text.value = error
            elif wrote:
                status_text.value = note or "Persian speech written into Persian Output"
            else:
                status_text.value = note or "No Persian speech recognized. Speak again, a little closer to the microphone."
            page.update()

    def on_mic_click(_):
        nonlocal mic_listening
        with mic_ui:
            _on_mic_click_locked()

    def _on_mic_click_locked():
        nonlocal mic_listening
        if mic_listening:
            mic_stop.set()
            status_text.value = "Stopping…"
            page.update()
            return
        if not speech_enabled():
            status_text.value = (
                "Speech recognition is turned off. To use the mic, run the Pinglish "
                "installer again and tick “Enable speech recognition”."
            )
            page.update()
            return
        mic_listening = True
        mic_stop.clear()
        _set_mic_listening(True)
        _bind_escape_stop(True)
        # "Listening on …" follows once the mic really sends sound (about a
        # second for a Bluetooth headset), so speech is not started too early.
        status_text.value = "Starting the microphone… speak when it says Listening."
        page.update()

        holder ={"error": None, "note": "", "wrote": False}

        # Every result is applied on the Flet loop (see _on_ui), so each partial
        # and phrase is drawn as soon as it arrives, in the order it was heard.
        def apply_live(kind: str, text: str, slots: Optional[List[Dict]] = None):
            if kind == "device":
                if mic_listening and not mic_stop.is_set():
                    status_text.value = f"Listening on {text}. Speak Persian. Esc stops."
                _log_launch(f"Microphone listening: {text}")
                page.update()
                return
            with mic_ui:
                changed = _show_live_persian(text, kind == "commit", slots)
                if changed and text.strip():
                    holder["wrote"] = True
                    if kind == "commit":
                        _log_launch(f"Microphone phrase words={len(text.split())}")
                if changed:
                    page.update()

        def finish():
            _finish_mic(holder["error"], holder["wrote"], holder["note"])

        def post(kind: str, text: str):
            # The Pinglish lookup runs here, off the UI thread.
            try:
                slots = _slots_from_dictation(text) if text and text.strip() else []
            except Exception as ex:
                _log_launch(f"Dictation Pinglish failed: {ex}")
                slots = None  # retried on the UI thread
            _on_ui(apply_live, kind, text, slots)

        def worker():
            try:
                holder["note"] = listen_persian(
                    mic_stop,
                    lambda text: post("partial", text),
                    lambda text: post("commit", text),
                    lambda name: _on_ui(apply_live, "device", name),
                ) or ""
            except SpeechError as ex:
                holder["error"] = str(ex)
                _log_launch(f"Microphone: {ex}")
            except Exception as ex:
                _log_launch(f"Microphone failed: {ex}")
                holder["error"] = "Microphone failed. Try again."
            finally:
                # Posted after every phrase, so the last words are drawn first.
                _on_ui(finish)

        threading.Thread(target=worker, name="finglish-mic-worker", daemon=True).start()

    # ---------------- Action Buttons ----------------
    def on_convert_click(_):
        if source == "english":
            translate_english(english_field.value or "", wait=False)
        else:
            perform_conversion(input_field.value or "", from_user=True)

    def on_copy_persian(_):
        if current_persian:
            pyperclip.copy(current_persian)
            status_text.value = "Persian text copied to clipboard"
            page.update()

    def on_copy_both(_):
        if last_input_text and current_persian:
            combined = f"{last_input_text}\n{current_persian}"
            pyperclip.copy(combined)
            status_text.value = "Both texts copied"
            page.update()

    def on_convert_clipboard(_):
        try:
            clip = pyperclip.paste()
            if clip and clip.strip():
                input_field.value = clip
                perform_conversion(clip, from_user=True)
                status_text.value = "Converted from clipboard"
            else:
                status_text.value = "Clipboard is empty"
            page.update()
        except Exception as e:
            status_text.value = f"Clipboard error: {e}"
            page.update()

    def on_clear(_):
        nonlocal word_slots, current_persian, selected_slot_index, draft_len, draft_input
        set_source("pinglish")
        input_field.value = ""
        english_field.value = ""
        word_slots = []
        current_persian = ""
        selected_slot_index = None
        draft_len = 0
        draft_input = ""
        render_output()
        status_text.value = "Cleared"
        page.update()

    def on_quit_app(_):
        """Fully quit the app from the main window (stops tray icon too)."""
        shutdown_app()

    def on_paste_to_previous(_):
        """Best-effort: copy Persian to clipboard then try to paste into the previously active window."""
        if not current_persian:
            return
        try:
            pyperclip.copy(current_persian)
            # Give user a moment to have focused another window, or try to restore last one.
            # Simple heuristic: minimize our window briefly, then send Ctrl+V
            page.window.minimized = True
            page.update()
            time.sleep(0.35)           # allow user / OS to switch focus
            pyautogui.hotkey("ctrl", "v")
            status_text.value = "Sent Persian via clipboard + Ctrl+V (check target app)"
            # Restore after a bit
            time.sleep(0.6)
            page.window.minimized = False
            page.window.visible = True
            page.update()
        except Exception as ex:
            status_text.value = f"Paste simulation error: {ex}"
            page.window.minimized = False
            page.update()

    # ---------------- Hotkey ----------------
    hotkey_registered = False

    def register_hotkey():
        nonlocal hotkey_registered
        try:
            if hotkey_registered:
                try:
                    keyboard.remove_hotkey(settings.hotkey)
                except Exception:
                    pass
            keyboard.add_hotkey(
                settings.hotkey,
                lambda: page.run_thread(_focus_app_and_select_input),
                suppress=False,
            )
            hotkey_registered = True
            print(f"Global hotkey registered: {settings.hotkey}")
        except Exception as ex:
            print("Hotkey registration failed (may need admin rights or different combo):", ex)
            raise  # let caller decide how to surface it

    def _focus_app_and_select_input():
        # Called from keyboard thread (Strg+D). Works even when window was hidden via X.
        def action():
            try:
                _show_window_from_tray(page, "hotkey Strg+D")
            except Exception as ex:
                print("Focus action error (hotkey):", ex)
        page.run_thread(action)

    # ---------------- Layout ----------------
    def _section_label(icon, title: str, note: Optional[ft.Text] = None):
        lines = [label(title, "heading", weight=ft.FontWeight.W_600, color=C_TEXT, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)]
        return ft.Row(
            [
                ft.Container(
                    content=ft.Icon(icon, size=18, color=C_ON_PRIMARY_LIGHT),
                    width=34,
                    height=34,
                    bgcolor=C_PRIMARY_LIGHT,
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(lines + ([note] if note else []), spacing=0, tight=True, expand=True),
            ],
            spacing=12,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _card(heading, body, buttons=()):
        return ft.Container(
            content=ft.Column(
                [
                    ft.Row([heading, *buttons], height=44, spacing=2, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    body,
                ],
                spacing=14,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            bgcolor=C_CARD,
            border_radius=18,
            padding=ft.Padding(left=20, right=20, top=12, bottom=18),
            border=ft.Border.all(1, C_BORDER),
            shadow=ft.BoxShadow(
                blur_radius=18, color=ft.Colors.with_opacity(0.06, ft.Colors.BLACK), offset=ft.Offset(0, 4)
            ),
        )

    def _small_button(icon, tooltip: str, on_click):
        return ft.IconButton(
            icon=icon, icon_size=18, icon_color=C_MUTED, width=36, height=36, padding=0,
            tooltip=tooltip, on_click=on_click,
        )

    def _shortcut(keys: str, action: str):
        return ft.Row(
            [
                ft.Container(
                    content=label(keys, "small", weight=ft.FontWeight.W_600, color=C_TEXT),
                    padding=ft.Padding(left=8, right=8, top=2, bottom=3),
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                    border_radius=6,
                ),
                label(action, "small", color=C_MUTED),
            ],
            spacing=6,
            tight=True,
        )

    shortcuts = ft.Row(
        [_shortcut("Strg + D", "Show"), _shortcut("Esc", "Stop mic"), _shortcut("Strg + Shift + Q", "Quit")],
        spacing=16,
        tight=True,
    )
    live_switch = ft.Switch(
        label="Live convert",
        value=settings.live_conversion,
        on_change=lambda e: setattr(settings, "live_conversion", e.control.value) or settings.save(),
    )
    quit_btn = ft.IconButton(
        icon=ft.Icons.POWER_SETTINGS_NEW, icon_color=ft.Colors.ERROR, icon_size=20,
        tooltip="Quit Pinglish (Strg + Shift + Q)", on_click=on_quit_app,
    )
    tagline = label("Pinglish, English and Persian", "small", color=C_MUTED, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS)
    header_content = ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Text("ف", size=20, font_family=PERSIAN_FONT, color=ft.Colors.WHITE, weight=ft.FontWeight.W_700),
                    width=42,
                    height=42,
                    # The logo keeps its own colours in light and dark mode.
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment(-1, -1), end=ft.Alignment(1, 1), colors=["#4350B8", "#00897B"],
                    ),
                    border_radius=12,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(
                    [label(APP_NAME, "title", weight=ft.FontWeight.W_700, color=C_TEXT), tagline],
                    spacing=0,
                    tight=True,
                    expand=True,
                ),
                shortcuts,
                quit_btn,
            ],
            spacing=14,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )
    header = ft.Container(
        content=header_content,
        alignment=ft.Alignment.CENTER,
        padding=ft.Padding(left=0, right=0, top=10, bottom=10),
        bgcolor=C_CARD,
        border=ft.Border(bottom=ft.BorderSide(1, C_BORDER)),
    )

    # Each action exists as a button with text and, for narrow windows, as an icon.
    actions = [
        ("Copy", ft.Icons.CONTENT_COPY, "Copy the Persian text", on_copy_persian),
        ("Both", ft.Icons.COPY_ALL, "Copy your text and the Persian", on_copy_both),
        ("Clipboard", ft.Icons.CONTENT_PASTE_GO, "Convert the text in the clipboard", on_convert_clipboard),
        ("Paste back", ft.Icons.SEND, "Paste the Persian into the window you used before", on_paste_to_previous),
        ("Clear", ft.Icons.CLEAR, "Clear all fields", on_clear),
    ]
    wide_actions = [
        ft.OutlinedButton(
            text, icon=icon, tooltip=hint, on_click=run,
            style=ft.ButtonStyle(side=ft.BorderSide(1, C_BORDER), bgcolor=C_CARD),
        )
        for text, icon, hint, run in actions
    ]
    narrow_actions = [
        ft.IconButton(icon=icon, icon_color=C_PRIMARY, icon_size=20, tooltip=f"{text}: {hint}", on_click=run)
        for text, icon, hint, run in actions
    ]
    action_row = ft.Row(
        [ft.FilledButton("Convert", icon=ft.Icons.AUTORENEW, on_click=on_convert_click), *wide_actions, *narrow_actions],
        spacing=8,
        tight=True,
    )
    toolbar = ft.Row(
        [
            action_row,
            live_switch,
        ],
        wrap=True,
        spacing=8,
        run_spacing=4,
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    service_text = label("", "small", color=C_MUTED)

    def show_service():
        service = online["service"]
        service_text.value = "Offline" if service == translate_online.OFFLINE else translate_online.NAMES[service]
        service_text.tooltip = "Service that translates your English text"

    show_service()
    pinglish_side = _card(_section_label(ft.Icons.KEYBOARD, "Pinglish Input", pinglish_note), input_field)
    english_side = _card(
        _section_label(ft.Icons.LANGUAGE, "English Input", english_note),
        english_field,
        [
            service_text,
            _small_button(ft.Icons.CONTENT_COPY, "Copy the English text", on_copy_english),
            _small_button(ft.Icons.TUNE, "Offline or online translation", on_translation_settings),
            _small_button(ft.Icons.OPEN_IN_NEW, "Open in Google Translate (browser)", on_open_google),
        ],
    )
    mic_btn = ft.IconButton(
        icon=ft.Icons.MIC,
        icon_color=ft.Colors.ON_PRIMARY,
        bgcolor=C_PRIMARY,
        icon_size=22,
        width=44,
        height=44,
        tooltip="Speak Persian. The text appears as you talk. Esc stops.",
        on_click=on_mic_click,
    )
    output_card = _card(
        _section_label(
            ft.Icons.TRANSLATE,
            "Persian Output",
            label("Click a word to correct it", "small", color=C_MUTED, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
        ),
        persian_output_box,
        [mic_btn],
    )
    suggestions_height = ft.Container(width=0)
    suggestions_card = _card(
        _section_label(ft.Icons.SPELLCHECK, "Suggested Alternatives"),
        ft.Row(
            [suggestions_height, ft.Column([sa_hint, sa_active_row], tight=True, spacing=0, expand=True)],
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
    )
    cards = ft.ResponsiveRow(
        [pinglish_side, english_side, output_card, suggestions_card], spacing=look.GAP, run_spacing=look.GAP,
    )
    content = ft.Container(
        content=ft.Column(
            [toolbar, cards], spacing=14, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
    )
    status_content = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.CIRCLE, size=8, color=C_ACCENT),
                status_text,
                label(f"V{APP_VERSION}", "small", color=C_MUTED),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
    )

    def fit_window(width: float, height: float):
        """Arrange the window for its size: columns, text sizes, width of the content."""
        nonlocal text_sizes
        two_columns = width >= look.TWO_COLUMNS_FROM
        for card, columns in ((pinglish_side, 6), (english_side, 6), (output_card, 8), (suggestions_card, 4)):
            card.col = columns if two_columns else 12
        for box in (header_content, content, status_content):
            box.width = look.content_width(width)
        shortcuts.visible = width >= 900
        action_row.spacing = 8 if two_columns else 0
        for button in wide_actions:
            button.visible = two_columns
        for button in narrow_actions:
            button.visible = not two_columns
        for field in (input_field, english_field):
            field.min_lines = min(8, max(3, int((height - 500) / 60))) if two_columns else 3
            field.max_lines = max(8, field.min_lines)
        # Side by side, both lower cards are equally high while the text is short.
        output_height.height = min(260, max(60, height - 640)) if two_columns else 60
        suggestions_height.height = output_height.height + 28 if two_columns else 0
        new_sizes = {name: look.fluid(name, width) for name in look.SIZES}
        if new_sizes != text_sizes:
            text_sizes = new_sizes
            for text, name in sized:
                text.size = text_sizes[name]
            for field in (input_field, english_field):
                field.text_size = text_sizes["input"]
            render_persian_output()

    def on_resize(e):
        if e.width >= 200 and e.height >= 200:  # hidden or minimized windows report a tiny size
            fit_window(e.width, e.height)
            page.update()

    fit_window(page.width or window_width, page.height or window_height)
    page.on_resize = on_resize

    page.add(
        ft.Column(
            [
                header,
                ft.Column(
                    [ft.Container(content=content, padding=ft.Padding(left=0, right=0, top=14, bottom=20), alignment=ft.Alignment.TOP_CENTER)],
                    scroll=ft.ScrollMode.AUTO,
                    expand=True,
                    horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                ft.Container(
                    content=status_content,
                    alignment=ft.Alignment.CENTER,
                    padding=ft.Padding(left=0, right=0, top=7, bottom=7),
                    bgcolor=C_CARD,
                    border=ft.Border(top=ft.BorderSide(1, C_BORDER)),
                ),
            ],
            spacing=0,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
    )
    print("DEBUG: UI elements added to page.")

    # ---------------- Boot sequence ----------------
    # Final force show in taskbar / visible (helps when launched via hidden VBS + pythonw)
    page.window.skip_task_bar = False
    page.window.minimized = False
    page.window.visible = True
    page.update()
    _log_launch("Window forced visible + skip_taskbar=False")
    print("DEBUG: Final window visibility forced. About to set up tray/hotkey.")

    # Register global hotkey (non-blocking) - best effort
    try:
        _log_launch("Registering global hotkey")
        register_hotkey()
        _log_launch("Hotkey registered successfully")
    except Exception as ex:
        _log_launch(f"Hotkey registration failed: {ex}")
        print("Warning: Could not register global hotkey:", ex)
        status_text.value = "Hotkey Registrierung fehlgeschlagen — App als Administrator starten oder anderes Tastenkürzel versuchen (aktuell: Strg + D)"
        page.update()

    _shutting_down = False

    def shutdown_app():
        """Gracefully stop tray/hotkey and destroy the Flet window so the process exits."""
        nonlocal _shutting_down
        if _shutting_down:
            return
        _shutting_down = True
        mic_stop.set()
        _log_launch("Shutting down application")

        try:
            # Hidden in the tray or minimized, the window reports a tiny size
            # (seen: 160 x 28). Only keep a size the window really had on screen.
            width = int(page.window.width or 0)
            height = int(page.window.height or 0)
            if width >= look.MIN_WINDOW[0] and height >= look.MIN_WINDOW[1]:
                settings.window_width = width
                settings.window_height = height
            settings.save()
        except Exception:
            pass

        try:
            keyboard.unhook_all()
        except Exception:
            pass

        if _tray_icon is not None:
            def stop_tray():
                try:
                    _tray_icon.stop()
                except Exception:
                    pass

            threading.Thread(target=stop_tray, daemon=True).start()

        async def destroy_window():
            try:
                await page.window.destroy()
            except Exception as ex:
                _log_launch(f"window.destroy failed: {ex}")
                os._exit(0)

        # Quit must always end the app. If the window does not close in time
        # (hidden, busy, or the client stopped answering), exit anyway; the
        # job object from _close_window_with_app then closes flet.exe too.
        def force_exit():
            _log_launch("Window did not close in time - exiting")
            os._exit(0)

        threading.Timer(4.0, force_exit).start()
        try:
            page.run_task(destroy_window)
        except Exception as ex:
            _log_launch(f"Could not ask the window to close: {ex}")
            os._exit(0)

    def on_keyboard(e: ft.KeyboardEvent):
        key = (e.key or "").lower()
        if e.ctrl and e.shift and not e.alt and key == "q":
            shutdown_app()
            return
        if mic_listening and key == "escape":
            _stop_mic_from_key()

    page.on_keyboard_event = on_keyboard

    try:
        keyboard.add_hotkey(
            "ctrl+shift+q",
            lambda: page.run_thread(shutdown_app),
            suppress=False,
        )
        _log_launch("Shortcuts ready: Esc stops mic, Strg+Shift+Q quits")
    except Exception as ex:
        _log_launch(f"Command hotkeys failed: {ex}")

    # Start tray icon in background thread - best effort
    def start_tray():
        try:
            _log_launch("Starting tray thread")
            run_tray(page, shutdown_app)
        except Exception as e:
            _log_launch(f"Tray failed: {e}")
            _show_error_box(f"Tray icon could not start: {e}")

    tray_thread = threading.Thread(target=start_tray, daemon=True)
    tray_thread.start()
    _log_launch("Tray thread started - app should now be visible")

    # Hide to tray on X (keep running). Flet 0.85 reports close via WindowEvent.type, not Event.data.
    def on_window_event(e):
        if e.type == ft.WindowEventType.CLOSE:
            print("DEBUG: window close event - hiding to tray")
            _hide_window_to_tray(page, "X close button")

    page.window.on_event = on_window_event

    # Opening Pinglish again while it runs brings this window back, like Strg+D.
    _listen_for_second_launch(
        lambda: page.run_thread(lambda: _show_window_from_tray(page, "second launch"))
    )

    _log_launch("on_close handler installed (X hides window to tray, keeps background)")

    status_text.value = (
        "Speak with the mic — Persian appears as you talk. "
        "Esc stops the mic. Strg+Shift+Q quits. Strg+D shows the window."
    )
    page.update()
    _schedule_native_window_icon()

    def _probe_mic():
        try:
            _log_launch(probe_microphone())
        except Exception as ex:
            _log_launch(f"Microphone probe failed: {ex}")

    if speech_enabled():
        threading.Thread(target=_probe_mic, daemon=True).start()
    print("DEBUG: main() setup complete. ft.run should now show the window. (If you don't see the GUI, an error likely happened after this or in a background thread.)")


# ----------------------------- Single instance -----------------------------
# Only one Pinglish runs per Windows session. A second launch (Start menu,
# desktop icon, autostart) asks the running one to show its window, then exits.
# Two copies would also fight over the Strg+D hotkey and the tray icon.
SINGLE_INSTANCE_MUTEX = "PinglishSingleInstance"
SHOW_WINDOW_EVENT = "PinglishShowWindow"
_instance_handles: Dict[str, int] = {}  # kept open for the life of this process


def _claim_single_instance() -> bool:
    """True when no other Pinglish is running. Otherwise wakes the running one."""
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.CreateEventW.restype = wintypes.HANDLE
        kernel32.CreateEventW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.OpenEventW.restype = wintypes.HANDLE
        kernel32.OpenEventW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.SetEvent.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

        mutex = kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX)
        already_running = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS
        if not mutex:
            return True  # cannot tell; never block the app from starting
        if not already_running:
            _instance_handles["mutex"] = mutex
            # Auto-reset event: each SetEvent from a later launch wakes the listener once.
            event = kernel32.CreateEventW(None, False, False, SHOW_WINDOW_EVENT)
            if event:
                _instance_handles["event"] = event
            return True

        kernel32.CloseHandle(mutex)
        # This process was just started by the user, so it may hand the right
        # to come to the front to the running window (another process).
        try:
            ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY
        except Exception:
            pass
        # The first copy creates the event right after its mutex; wait briefly
        # in case both were started at the same moment.
        for _ in range(25):
            event = kernel32.OpenEventW(0x0002, False, SHOW_WINDOW_EVENT)  # EVENT_MODIFY_STATE
            if event:
                kernel32.SetEvent(event)
                kernel32.CloseHandle(event)
                break
            time.sleep(0.2)
        return False
    except Exception as ex:
        _log_launch(f"Single-instance check failed: {ex}")
        return True


def _listen_for_second_launch(on_show) -> None:
    """Call on_show() each time another launch asks this Pinglish to appear."""
    event = _instance_handles.get("event")
    if not event:
        return
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]

    def wait_loop():
        while True:
            if kernel32.WaitForSingleObject(event, 0xFFFFFFFF) != 0:  # INFINITE; 0 = signaled
                return
            try:
                on_show()
            except Exception as ex:
                _log_launch(f"Show on second launch failed: {ex}")

    threading.Thread(target=wait_loop, daemon=True, name="second-launch").start()


_APP_JOB = None  # keeps the job handle open for the life of this process


def _close_window_with_app() -> bool:
    """Make Windows close the Flet window whenever this Python process ends.

    The window is a separate program (flet.exe) and it ignores its own X
    button (prevent_close), so when Python crashed the window stayed on
    "Working..." and only Task Manager could end it. This process and its
    children go into a job that Windows ends as soon as the job's last handle,
    held only here, closes - on a normal exit or a crash.
    """
    global _APP_JOB
    try:
        from ctypes import wintypes

        class _IoCounters(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in (
                "ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

        class _BasicLimits(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", wintypes.DWORD),
                ("SchedulingClass", wintypes.DWORD),
            ]

        class _ExtendedLimits(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", _BasicLimits),
                ("IoInfo", _IoCounters),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        kernel32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]

        job = kernel32.CreateJobObjectW(None, None)
        if not job:
            return False
        limits = _ExtendedLimits()
        limits.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not kernel32.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
            return False  # 9 = JobObjectExtendedLimitInformation
        if not kernel32.AssignProcessToJobObject(job, kernel32.GetCurrentProcess()):
            return False
        _APP_JOB = job
        return True
    except Exception as ex:
        _log_launch(f"Window/process link not set: {ex}")
        return False


def _self_test(report: str) -> None:
    """Pinglish.exe --self-test FILE: check that a finished build can translate."""
    lines = [
        translator.translate('Hello, how are you today? I use "Agents".', "en", "fa"),
        translator.translate("خیلی دلم برات تنگ شده.", "fa", "en"),
        convert("salam khubi?"),
        sentence_to_pinglish(translator.translate("How was your day?", "en", "fa"))[0],
        punctuate("این خبر خیلی خوبه من خوشحالم"),
    ]
    Path(report).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        _self_test(sys.argv[2])
        sys.exit(0)
    # Run as a desktop Flet app (0.8x+ style).
    # ft.run(main, ...) is the current recommended way (main is positional).
    # Use absolute assets_dir for reliability when launched via VBS/pythonw.
    if not _claim_single_instance():
        _log_launch("Pinglish is already running - showed its window instead of starting again")
        sys.exit(0)
    try:
        assets_dir = str((RES_DIR / "assets").resolve())
        # Must be set before flet.exe starts. The client reads this and stops
        # using the shared Flet taskbar identity.
        os.environ["FLET_APP_USER_MODEL_ID"] = APP_USER_MODEL_ID
        # Before flet.exe starts, so the window joins this process's job.
        _log_launch(f"Window closes with the app: {_close_window_with_app()}")
        _log_launch(f"Packaged (MSIX): {PACKAGED_APP_ID or 'no'}")
        _log_launch("Starting ft.run with hidden launcher")
        ft.run(main, assets_dir=assets_dir)
    except Exception as e:
        _log_launch(f"FATAL: {type(e).__name__}: {e}")
        _show_error_box(f"Pinglish konnte nicht gestartet werden:\n\n{type(e).__name__}: {e}\n\n"
                        f"Log-Datei: data/finglish_launch.log\n\n"
                        "Tipp: Versuche run.bat für Fehlermeldungen im Konsolenfenster.")
        raise
