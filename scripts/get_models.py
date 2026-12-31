"""Download the offline translation models into models/ (about 45 MB).

Run once before starting Pinglish from source:  python scripts/get_models.py
The Windows build runs it too. Files are Mozilla's Firefox Translations models
(MPL 2.0, https://github.com/mozilla/translations). Each is checked against its
SHA-256, so a changed or damaged download is refused.
"""
import gzip
import hashlib
import sys
import urllib.request
from pathlib import Path

BASE = "https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data/models"
EN_FA = "en-fa/h1-2025_c_TYU1BOTByxOnnkAunO7g/exported"
FA_EN = "fa-en/h1-2025_dyvKzoMQToKWHx7bbP-TtQ/exported"
FILES = {
    f"{EN_FA}/model.enfa.intgemm.alphas.bin":
        "456ad3952bcc59d208c76baba4dcef340ee4239416bd760d6fec27f9a16228f8",
    f"{EN_FA}/vocab.enfa.spm":
        "6435d3d9d766159fe192ab90892540b438ad7adb7ab4ea4049f68d0b4cdea3bd",
    f"{FA_EN}/model.faen.intgemm.alphas.bin":
        "aa326306c177e11129de5bfeba518abc499c0b6005492766748a9c9ea6f4c712",
    f"{FA_EN}/vocab.faen.spm":
        "bf36943053883d6c0fc98c2985f676a0a37042e796bad0e3df0a813d9d5393f4",
}
TARGET = Path(__file__).resolve().parents[1] / "models"


def main() -> int:
    TARGET.mkdir(exist_ok=True)
    for source, digest in FILES.items():
        path = TARGET / source.rsplit("/", 1)[1]
        if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            print(f"ok          {path.name}")
            continue
        with urllib.request.urlopen(f"{BASE}/{source}.gz", timeout=60) as response:
            data = gzip.decompress(response.read())
        if hashlib.sha256(data).hexdigest() != digest:
            print(f"{path.name}: wrong checksum, not saved", file=sys.stderr)
            return 1
        path.write_bytes(data)
        print(f"downloaded  {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
