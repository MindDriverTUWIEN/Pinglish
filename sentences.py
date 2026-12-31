"""Find sentence ends in Persian without punctuation, for the translator.

Speech recognition returns no marks: سلام امیر خوبی ببین ما صحبت کردیم. The
translation model then reads one long sentence, gets it wrong and may drop parts.
punctuate() prepares the copy that is translated. The text on the screen is not
changed.
"""
from __future__ import annotations

import re
from functools import lru_cache

from paths import RES_DIR

PAUSE = "\u2063"  # after a word: the speaker paused here
_DATA = RES_DIR / "data" / "sentence_ends.tsv"
_THRESHOLD = 1.0
_PAUSE_BONUS = 2.5
_AVERAGE = -2.05  # log odds that any word ends a sentence
_UNKNOWN = (-1.5, -1.0)

_THANKS = {"مرسی", "ممنون", "ممنونم", "متشکرم"}
_HELLO = {"سلام", "درود", "الو", "بخیر"}
_LOOK = {"ببین", "ببینید", "ببینین"}
_NOT_BEFORE_LOOK = {"بیا", "بیاید", "بیاین", "برو", "برید", "که", "تا", "و", "باید", "بذار", "بزار", "خودت", "اول", "رو", "را"}
# How are you: a question right after hello and a name.
_HOW = re.compile(
    r"(?:(?:حالت|حالتون|حال شما) )?(?:خوبی|خوبید|خوبین|خوبه|چطوری|چطورید|چطورین|چطوره|چطور است)"
    r"(?: (?:خوشی|خوشید|سلامتی|شما))?(?= |$)"
)
_NOT_A_NAME = set("من ما تو شما این اون آن یه یک امروز امشب دیروز دیشب فردا هوا کار از به با برای که و خیلی چه".split())
_NEWS = re.compile(r"چه خبرا?(?= |$)(?! از)")
_ENDING = re.compile(r"(?:ن?می‌?)\S+?(?:م|ی|ه|یم|ید|ین|ن|ند|مت|مش|متون)$")


@lru_cache(maxsize=1)
def _scores() -> dict[str, tuple[float, float]]:
    scores = {}
    try:
        for line in _DATA.read_text(encoding="utf-8").splitlines():
            if not line.startswith("#"):
                word, last, first = line.split("\t")
                scores[word] = (int(last) / 10, int(first) / 10)
    except (OSError, ValueError):
        pass
    return scores


def _score(word: str) -> tuple[float, float]:
    found = _scores().get(word.replace("ً", ""))
    if found:
        return found
    return (1.5, -3.0) if _ENDING.match(word) else _UNKNOWN


def _opening(words: list[str]) -> tuple[str, int]:
    """سلام امیر خوبی چه خبر → "سلام امیر، خوبی؟ چه خبر؟" and the words used."""
    if words[0] not in _HELLO and not (len(words) > 1 and words[1] == "بخیر"):
        return "", 0
    for name_end in range(1, min(len(words), 6)):
        if words[name_end - 1] in _NOT_A_NAME:
            break
        rest = " ".join(words[name_end:])
        how = _HOW.match(rest) or _NEWS.match(rest)
        if not how:
            continue
        following = rest[how.end():].split()
        if following and _score(following[0])[1] < -3:  # سلام علی خوبی داشت: not a question
            continue
        done = [" ".join(words[:name_end]) + "،"]
        while how:
            # خوبی؟ alone is translated as "Are you okay?"; چطوری؟ as "How are you?"
            polite = re.search(r"خوبید|خوبین|چطورید|چطورین|حالتون|شما", how[0])
            done.append("چه خبر؟" if how[0].startswith("چه خبر") else "چطورید؟" if polite else "چطوری؟")
            rest = rest[how.end():].lstrip()
            how = _HOW.match(rest) or _NEWS.match(rest)
        return " ".join(done), len(words) - len(rest.split())
    return "", 0


def _sentences(text: str, marked: bool) -> str:
    """Add marks to a run of words. marked: a mark already follows it."""
    tokens = text.split()
    pauses = {i for i, token in enumerate(tokens) if token.endswith(PAUSE)}
    words = [token.rstrip(PAUSE) for token in tokens]
    if not words:
        return ""
    opening, used = _opening(words)
    if used == len(words) and marked:  # the user's own mark ends it
        opening = opening[:-1]
    out = [opening] if opening else []
    start = used
    for i in range(used, len(words) - 1):
        word, after = words[i], words[i + 1]
        size, left = i + 1 - start, len(words) - i - 1
        if after in _LOOK and word not in _NOT_BEFORE_LOOK:
            split = True
        elif word in _THANKS and size == 1 and after not in _THANKS and left > 2:
            split = True
        elif size < 2 or left < 2:
            split = False
        else:
            score = _score(word)[0] + _score(after)[1] + _AVERAGE + (_PAUSE_BONUS if i in pauses else 0)
            split = score > _THRESHOLD
        if split:
            out.append(" ".join(words[start:i + 1]) + ".")
            start = i + 1
    if start < len(words):
        out.append(" ".join(words[start:]))
    return " ".join(out)


def punctuate(text: str) -> str:
    """Add missing . and ؟ to Persian text. Marks that are there stay."""
    lines = []
    for line in text.split("\n"):
        done = []
        for part in re.split(r"([^.!?؟؛…:,،]*[.!?؟؛…:,،]+(?=\s|\u2063|$))", line):
            if not part.strip():
                continue
            mark = re.search(r"[.!?؟؛…:,،]+$", part.strip().rstrip(PAUSE))
            body = part.strip().rstrip(PAUSE)
            done.append(_sentences(body[:mark.start()], True) + mark[0] if mark else _sentences(part, False))
        lines.append(" ".join(done))
    return "\n".join(lines).replace(PAUSE, "")
