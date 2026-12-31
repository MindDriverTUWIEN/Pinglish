"""Build data/pronunciation.tsv: how Persian words are spoken, in Pinglish.

Persian does not write short vowels, so Pinglish for a Persian text needs a word
list. This one is counted from HomoRich, about 500,000 Persian sentences with
their pronunciation (CC0, https://github.com/MahtaFetrat/HomoRich-G2P-Persian).

    git clone --depth 1 https://github.com/MahtaFetrat/HomoRich-G2P-Persian
    pip install pyarrow
    python scripts/build_pronunciation.py HomoRich-G2P-Persian

Columns: Persian word, Pinglish, how often in percent the word is spoken with the
linking -e (ketab-e man), how often the word before it is, and 1 if typing the
Pinglish should give this word because the engine alone gives no real word.
"""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "pronunciation.tsv"
MIN_COUNT = 3

_FORMS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ۀ": "ه", "أ": "ا", "إ": "ا", "ؤ": "و", "ة": "ه"})
_MARKS = re.compile("[ً-ٰٟـ]")
_WORD = r"[آ-ی‌ئء]+"
_SOUNDS = {"A": "a", "S": "sh", "C": "ch", "x": "kh", "q": "gh", "Z": "zh", "u": "oo", "?": ""}


# Corrections: common words that are wrong in the data. Pinglish, linking -e %
# and linking -e % of the word before it.
FIXES = {
    "کنی": ("koni", 0, 1), "می‌کنی": ("mikoni", 0, 1), "نمی‌کنی": ("nemikoni", 0, 1), "بکنی": ("bokoni", 0, 1),
    "سپاسگزارم": ("sepasgozaram", 0, 1), "می‌دونم": ("midoonam", 0, 1), "نمی‌دونم": ("nemidoonam", 0, 1),
    "بعد": ("ba'd", 5, 3), "نو": ("now", 0, 59), "مان": ("man", 0, 0), "تان": ("tan", 0, 0), "شان": ("shan", 0, 0),
}


def pinglish(sounds: str) -> str:
    text = "".join(_SOUNDS.get(ch, ch) for ch in sounds).lower()
    return re.sub(r"(ch|gh|kh|sh|zh)\1", r"\1", text)  # bachche → bache


def aligned(folder: Path):
    """(words, sounds, homograph, sentence mark after word) for each usable sentence."""
    import pyarrow.parquet as pq

    for path in sorted((folder / "data").glob("part_*.parquet")):
        table = pq.read_table(path, columns=["Grapheme", "Phoneme", "Homograph Grapheme"])
        for text, sounds, homograph in zip(*(column.to_pylist() for column in table.columns)):
            if not text or not sounds or re.search("[0-9۰-۹A-Za-z]", text):
                continue
            text = _MARKS.sub("", text.translate(_FORMS))
            words = [w.strip("‌") for w in re.findall(_WORD, text)]
            spoken = [s.rstrip("?") for s in re.findall("[A-Za-z?]+", sounds)]
            if len(words) == len(spoken):
                stops = [bool(re.match(r"\s*[.،؛:!?؟)«»\"]", gap)) for gap in re.split(_WORD, text)[1:]]
                yield words, spoken, homograph, stops


def typed_now(key: str) -> tuple[str, str | None]:
    """What typing key gives without this list; None if the dictionary decides."""
    import converter

    if key in converter._ALL_PATCHES:
        return key, None
    converter._SOUND_WORDS.clear()
    if len(key) > converter.ENGINE_MAX_LETTERS:
        return key, ""
    found = converter.convert_word(key)
    return key, found[0][0] if found else ""


def main(folder: Path) -> None:
    sentences = list(aligned(folder))
    heard: dict[str, Counter] = defaultdict(Counter)
    for words, spoken, homograph, _ in sentences:
        for word, sound in zip(words, spoken):
            if word != homograph and sound:  # homographs are overrepresented on purpose
                heard[word][sound] += 1

    base, total, linked = {}, Counter(), Counter()
    for word, sounds in heard.items():
        groups = defaultdict(lambda: [0, 0])
        for sound, n in sounds.items():
            stem = None
            if sound.endswith("ye") and sound[:-2] in sounds and sound[-3:-2] in tuple("eAuoia"):
                stem = sound[:-2]
            elif sound.endswith("e") and sound[:-1] in sounds and sound[-2:-1] not in tuple("eAou"):
                stem = sound[:-1]
            elif sound.endswith("e") and len(sound) > 2 and word[-1:] not in tuple("هیاو"):
                stem = sound[:-1]
            groups[stem or sound][0] += n
            groups[stem or sound][1] += n if stem else 0
        best = max(groups, key=lambda sound: groups[sound][0])
        base[word], total[word], linked[word] = best, *groups[best]

    before, before_linked = Counter(), Counter()
    for words, spoken, _, stops in sentences:
        for i in range(len(words) - 1):
            if not stops[i] and words[i] in base:
                before[words[i + 1]] += 1
                before_linked[words[i + 1]] += spoken[i] in (base[words[i]] + "e", base[words[i]] + "ye")
    prior = sum(before_linked.values()) / sum(before.values())

    spelled = {word: pinglish(sound) for word, sound in base.items()
               if total[word] >= MIN_COUNT and pinglish(sound).isalpha()}
    by_sound: dict[str, str] = {}
    for word in sorted(spelled, key=lambda w: (-total[w], w)):
        by_sound.setdefault(spelled[word], word)
    with Pool() as pool:
        typed = dict(pool.imap_unordered(typed_now, by_sound, chunksize=200))
    known = {word.replace("\u200c", "") for word in spelled}
    lines = []
    for word in sorted(spelled):
        key = spelled[word]
        now = typed[key]
        wins = int(by_sound[key] == word and now is not None and total[word] >= 5
                   and now.replace("\u200c", "") not in known)
        link = round(100 * (linked[word] + 4 * prior) / (total[word] + 4))
        link_before = round(100 * (before_linked[word] + 4 * prior) / (before[word] + 4))
        if word in FIXES:
            key, link, link_before = FIXES[word]
        lines.append(f"{word}\t{key}\t{link}\t{link_before}\t{wins}")
    OUT.write_text(
        "# Persian pronunciation in Pinglish, from HomoRich (CC0)\n"
        "# word<TAB>pinglish<TAB>linking -e %<TAB>linking -e before it %<TAB>typing gives this word\n"
        f"# Average linking -e: {round(100 * prior)}. Rebuild: python scripts/build_pronunciation.py FOLDER\n"
        + "\n".join(lines) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT}: {len(lines)} words, {sum(line.endswith('1') for line in lines)} help typing")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
