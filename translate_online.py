"""Optional online translation with the user's own Google or Microsoft key.

Off by default. Only text typed into the English box is sent, and only after
the user chose a service and entered a key.
"""
from __future__ import annotations

import html
import json
import urllib.error
import urllib.parse
import urllib.request

from paths import USER_DIR
from translator import TranslationError

OFFLINE, GOOGLE, MICROSOFT = "offline", "google", "microsoft"
NAMES = {OFFLINE: "offline on this PC", GOOGLE: "Google Translate", MICROSOFT: "Microsoft Translator"}
_CONFIG_FILE = USER_DIR / "translate_online.json"
_DEFAULTS = {"service": OFFLINE, "google_key": "", "microsoft_key": "", "microsoft_region": ""}


def load_config() -> dict[str, str]:
    try:
        saved = json.loads(_CONFIG_FILE.read_text(encoding="utf-8"))
        config = {key: str(saved.get(key, default)) for key, default in _DEFAULTS.items()}
    except (OSError, ValueError, AttributeError):
        config = dict(_DEFAULTS)
    if config["service"] not in NAMES:
        config["service"] = OFFLINE
    return config


def save_config(config: dict[str, str]) -> None:
    _CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")


def _post(url: str, body, headers: dict[str, str], name: str):
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8", **headers},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as ex:
        if ex.code in (400, 401, 403):
            raise TranslationError(f"{name} did not accept the key") from ex
        if ex.code == 429:
            raise TranslationError(f"{name}: limit reached") from ex
        raise TranslationError(f"{name} answered with error {ex.code}") from ex
    except (OSError, ValueError) as ex:
        raise TranslationError(f"{name} could not be reached") from ex


def engine(config: dict[str, str]):
    """The chosen service as an engine for translator.translate()."""
    service = config["service"]

    def google(text: str, source: str, target: str) -> str:
        answer = _post(
            "https://translation.googleapis.com/language/translate/v2",
            {"q": text, "source": source, "target": target, "format": "text"},
            {"X-Goog-Api-Key": config["google_key"]},
            NAMES[GOOGLE],
        )
        return html.unescape(answer["data"]["translations"][0]["translatedText"])

    def microsoft(text: str, source: str, target: str) -> str:
        headers = {"Ocp-Apim-Subscription-Key": config["microsoft_key"]}
        if config["microsoft_region"]:
            headers["Ocp-Apim-Subscription-Region"] = config["microsoft_region"]
        answer = _post(
            f"https://api.cognitive.microsofttranslator.com/translate?api-version=3.0&from={source}&to={target}",
            [{"Text": text}],
            headers,
            NAMES[MICROSOFT],
        )
        return answer[0]["translations"][0]["text"]

    return {GOOGLE: google, MICROSOFT: microsoft}[service]


def google_page(text: str, source: str, target: str) -> str:
    """Address of the Google Translate website with the text filled in."""
    query = {"sl": source, "tl": target, "op": "translate"}
    if len(text) <= 1500:  # browsers cut very long addresses
        query["text"] = text
    return "https://translate.google.com/?" + urllib.parse.urlencode(query)
