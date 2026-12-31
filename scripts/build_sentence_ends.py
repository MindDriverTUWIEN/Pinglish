"""Build data/sentence_ends.tsv: which Persian words end or start a sentence.

Counted from the punctuated sentences of HomoRich (CC0), see build_pronunciation.py.

    python scripts/build_sentence_ends.py HomoRich-G2P-Persian

Columns: word, score as last word, score as first word. Both are log odds against
the average word, times 10. sentences.py adds them up between two words.
"""
from __future__ import annotations

import math
import re
import sys
from collections import Counter
from pathlib import Path

from build_pronunciation import _FORMS, _MARKS, _WORD

OUT = Path(__file__).resolve().parents[1] / "data" / "sentence_ends.tsv"
MIN_COUNT = 5


def main(folder: Path) -> None:
    import pyarrow.parquet as pq

    count, last, first = Counter(), Counter(), Counter()
    for path in sorted((folder / "data").glob("part_*.parquet")):
        for text in pq.read_table(path, columns=["Grapheme"]).column(0).to_pylist():
            text = _MARKS.sub("", (text or "").translate(_FORMS)).strip()
            if text[-1:] not in tuple(".!?؟"):
                continue  # only complete sentences
            for sentence in re.split("[.!?؟]+", text):
                words = [w.strip("\u200c") for w in re.findall(_WORD, sentence)]
                if len(words) > 1:
                    count.update(words)
                    last[words[-1]] += 1
                    first[words[0]] += 1
    share = sum(last.values()) / sum(count.values())

    def score(part: Counter, word: str) -> int:
        def odds(p: float) -> float:
            return math.log(p / (1 - p))

        p = (part[word] + 2 * share) / (count[word] + 2)
        return round(10 * (odds(min(max(p, 0.0005), 0.98)) - odds(share)))

    lines = [f"{w}\t{score(last, w)}\t{score(first, w)}" for w in sorted(count) if count[w] >= MIN_COUNT]
    OUT.write_text(
        "# Persian words at the end and start of sentences, from HomoRich (CC0)\n"
        "# word<TAB>score as last word<TAB>score as first word (log odds x 10)\n" + "\n".join(lines) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT}: {len(lines)} words, average {math.log(share / (1 - share)):.2f}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
