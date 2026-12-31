"""Offline English <-> Persian translation.

Runs Mozilla's Firefox Translations models ("tiny" Marian transformers: six
encoder layers, two decoder layers with an SSRU cell) in NumPy. Nothing is sent
anywhere. The model files are listed in scripts/get_models.py and are used
unchanged, under the Mozilla Public License 2.0.
"""
from __future__ import annotations

import re
import struct
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np

from converter import persian_punctuation, split_quoted
from paths import RES_DIR

MODEL_DIR = RES_DIR / "models"
_HEADS = 8
_FLOAT32, _INTGEMM8 = 0x0404, 0x4101
_EOS, _UNK = 0, 1
_MAX_TOKENS = 128  # longer sentences are cut into pieces of this size


class TranslationError(Exception):
    """Shown to the user as it is."""


def model_files(source: str, target: str) -> tuple[Path, Path]:
    pair = source + target
    return MODEL_DIR / f"model.{pair}.intgemm.alphas.bin", MODEL_DIR / f"vocab.{pair}.spm"


def available(source: str, target: str) -> bool:
    return all(path.is_file() for path in model_files(source, target))


def _load_params(path: Path) -> dict[str, np.ndarray]:
    """Read a Marian binary file; 8-bit weights are turned back into floats."""
    raw = path.read_bytes()
    version, count = struct.unpack_from("<QQ", raw, 0)
    if version != 1:
        raise TranslationError("The translation model has an unknown format.")
    headers = [struct.unpack_from("<QQQQ", raw, 16 + 32 * i) for i in range(count)]
    pos = 16 + 32 * count
    names = []
    for length, *_ in headers:
        names.append(raw[pos:pos + length - 1].decode())
        pos += length
    shapes = []
    for _, _, dims, _ in headers:
        shapes.append(struct.unpack_from(f"<{dims}i", raw, pos))
        pos += 4 * dims
    padding, = struct.unpack_from("<Q", raw, pos)
    pos += 8 + padding
    params = {}
    for name, shape, (_, kind, _, size) in zip(names, shapes, headers):
        n = int(np.prod(shape))
        if name.endswith("_QuantMultA"):
            pass  # only for 8-bit activations
        elif kind == _FLOAT32:
            params[name] = np.frombuffer(raw, "<f4", n, pos).reshape(shape).copy()
        elif kind == _INTGEMM8:
            scale, = struct.unpack_from("<f", raw, pos + n)
            weights = np.frombuffer(raw, np.int8, n, pos).astype(np.float32) / scale
            # Every matrix except the word table is stored transposed.
            params[name] = weights.reshape(shape) if name == "Wemb" else weights.reshape(shape[::-1]).T.copy()
        pos += size
    return params


def _softmax(x: np.ndarray) -> np.ndarray:
    x = np.exp(x - x.max(axis=-1, keepdims=True))
    return x / x.sum(axis=-1, keepdims=True)


class _Model:
    def __init__(self, source: str, target: str):
        import sentencepiece

        model, vocab = model_files(source, target)
        self.p = _load_params(model)
        self.emb = self.p["Wemb"]
        self.dim = self.emb.shape[1]
        self.bias = self.p["decoder_ff_logit_out_b"][0]
        self.spm = sentencepiece.SentencePieceProcessor(model_proto=vocab.read_bytes())
        half = self.dim // 2
        steps = np.arange(4 * _MAX_TOKENS)[:, None] * np.exp(np.arange(half) * -(np.log(10000.0) / (half - 1)))
        self.positions = np.concatenate([np.sin(steps), np.cos(steps)], axis=1).astype(np.float32)

    def _linear(self, x, layer, w, b):
        return x @ self.p[f"{layer}_{w}"] + self.p[f"{layer}_{b}"]

    def _add_norm(self, x, residual, name):
        x = x + residual
        x = x - x.mean(axis=-1, keepdims=True)
        x = x / np.sqrt((x * x).mean(axis=-1, keepdims=True) + 1e-9)
        return x * self.p[f"{name}_ln_scale"] + self.p[f"{name}_ln_bias"]

    def _heads(self, x):
        return x.reshape(len(x), _HEADS, -1).transpose(1, 0, 2)

    def _keys_values(self, x, layer):
        return (self._heads(self._linear(x, layer, "Wk", "bk")).transpose(0, 2, 1),
                self._heads(self._linear(x, layer, "Wv", "bv")))

    def _attention(self, x, keys, values, layer):
        query = self._heads(self._linear(x, layer, "Wq", "bq"))
        weights = _softmax(query @ keys / np.sqrt(np.float32(self.dim // _HEADS)))
        out = (weights @ values).transpose(1, 0, 2).reshape(len(x), -1)
        return self._add_norm(self._linear(out, layer, "Wo", "bo"), x, f"{layer}_Wo")

    def _ffn(self, x, layer):
        out = np.maximum(self._linear(x, layer, "W1", "b1"), 0) @ self.p[f"{layer}_W2"] + self.p[f"{layer}_b2"]
        return self._add_norm(out, x, f"{layer}_ffn")

    def _run(self, ids: list[int]) -> list[int]:
        scale = np.sqrt(np.float32(self.dim))
        x = self.emb[ids] * scale + self.positions[:len(ids)]
        for i in range(1, 7):
            x = self._attention(x, *self._keys_values(x, f"encoder_l{i}_self"), f"encoder_l{i}_self")
            x = self._ffn(x, f"encoder_l{i}_ffn")
        context = [self._keys_values(x, f"decoder_l{i}_context") for i in (1, 2)]
        cells = [np.zeros((1, self.dim), np.float32) for _ in range(2)]
        previous = np.zeros((1, self.dim), np.float32)
        out: list[int] = []
        for step in range(min(3 * len(ids) + 10, len(self.positions))):
            y = previous + self.positions[step:step + 1]
            for i in range(2):
                layer = f"decoder_l{i + 1}"
                forget = 1 / (1 + np.exp(-self._linear(y, f"{layer}_rnn", "Wf", "bf")))
                cells[i] = forget * cells[i] + (1 - forget) * (y @ self.p[f"{layer}_rnn_W"])
                y = self._add_norm(np.maximum(cells[i], 0), y, f"{layer}_rnn_ffn")
                y = self._attention(y, *context[i], f"{layer}_context")
                y = self._ffn(y, f"{layer}_ffn")
            scores = self.emb @ y[0] + self.bias
            scores[_UNK] = -np.inf
            best = int(scores.argmax())
            if best == _EOS:
                break
            out.append(best)
            previous = self.emb[best:best + 1] * scale
        return out

    def translate(self, sentence: str) -> str:
        ids = self.spm.encode(sentence)
        pieces = [ids[i:i + _MAX_TOKENS] for i in range(0, len(ids), _MAX_TOKENS)]
        return " ".join(self.spm.decode(self._run(piece + [_EOS])) for piece in pieces)


_models: dict[tuple[str, str], _Model] = {}
_lock = threading.Lock()  # one translation at a time


@lru_cache(maxsize=512)
def _translate_sentence(sentence: str, source: str, target: str) -> str:
    with _lock:
        model = _models.get((source, target))
        if model is None:
            if not available(source, target):
                raise TranslationError("The offline translation model is missing. Install Pinglish again.")
            model = _models[(source, target)] = _Model(source, target)
        return model.translate(sentence)


# ----------------------------- Text around the model -----------------------------
_LETTER = re.compile(r"[^\W\d_]")
_ABBREVIATION = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr|Prof|St|vs|etc|No)|\b[A-Za-z]\.[A-Za-z]|\b[A-Z])\.$")
_HOLDER = re.compile(r"ZQ\s?([0-9۰-۹]+)", re.IGNORECASE)
_PLURAL = "ها|های|هایی|هایم|هایت|هایش|هایمان|هایتان|هایشان"


def split_sentences(line: str) -> list[str]:
    parts: list[str] = []
    for part in re.split(r"(?<=[.!?؟…])\s+", line.strip()):
        if parts and _ABBREVIATION.search(parts[-1]):
            parts[-1] += " " + part
        elif part:
            parts.append(part)
    return parts


def tidy_persian(text: str) -> str:
    """Half-spaces and Persian marks: می خواهم? → می‌خواهم؟"""
    text = re.sub(r"(?<![\w‌])(ن?می) (?=[آ-ی])", "\\1‌", text)
    text = re.sub(rf"(?<=[آ-ی]) ({_PLURAL})(?![\w‌])", "‌\\1", text)
    return persian_punctuation(text)


def _offline(text: str, source: str, target: str) -> str:
    lines = []
    for line in text.split("\n"):
        lines.append(" ".join(
            _translate_sentence(sentence, source, target) if _LETTER.search(sentence) else sentence
            for sentence in split_sentences(line)
        ))
    return "\n".join(lines)


def translate(text: str, source: str, target: str, engine=_offline) -> str:
    """Translate text; anything in double quotes is kept exactly as typed.

    engine(text, source, target) does the work, so an online service can be
    used the same way as the offline model.
    """
    def run(part: str) -> str:
        if not _LETTER.search(part):
            return part
        out = engine(part, source, target)
        return tidy_persian(out) if target == "fa" else out

    parts = split_quoted(text)
    quoted = [part for part, is_quoted in parts if is_quoted]
    if not quoted:
        return run(text)
    if not any(_LETTER.search(part) for part, is_quoted in parts if not is_quoted):
        return text
    # Each quoted term travels as ZQ1, ZQ2 …, which the models leave alone.
    numbers = iter(range(1, len(quoted) + 1))
    out = run("".join(f"ZQ{next(numbers)}" if is_quoted else part for part, is_quoted in parts))
    if sorted(int(n) for n in _HOLDER.findall(out)) == list(range(1, len(quoted) + 1)):
        return _HOLDER.sub(lambda m: quoted[int(m.group(1)) - 1], out)
    # A stand-in got lost: translate the text between the quotes piece by piece.
    pieces = []
    for part, is_quoted in parts:
        if is_quoted or not part.strip():
            pieces.append(part)
        else:
            left = part[:len(part) - len(part.lstrip())]
            right = part[len(part.rstrip()):]
            pieces.append(left + run(part.strip()) + right)
    return "".join(pieces)
