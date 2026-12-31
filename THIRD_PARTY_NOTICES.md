# Third-party notices

Pinglish itself is under the [MIT license](LICENSE). The finished app also
contains the following parts under their own licenses.

## Translation models

The files in `models/` are the English–Persian and Persian–English models of
Mozilla's Firefox Translations project, used unchanged.

- License: [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/)
- Source: <https://github.com/mozilla/translations>
- Exact files and checksums: `scripts/get_models.py`

## SentencePiece

Splits text into the pieces the models work with.

- License: [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0)
- Source: <https://github.com/google/sentencepiece>

## Word lists

`data/pronunciation.tsv` and `data/sentence_ends.tsv` are counted from the HomoRich dataset of Persian
sentences by Mahta Fetrat and others.

- License of the dataset: [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)
- Source: <https://github.com/MahtaFetrat/HomoRich-G2P-Persian>
- Built with: `scripts/build_pronunciation.py` and `scripts/build_sentence_ends.py`

## Others

The conversion engine, the user interface, the font and the audio library are
listed under Credits in the README.
