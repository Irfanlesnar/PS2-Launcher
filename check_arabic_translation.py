#!/usr/bin/env python3
"""Fail the OPL build if its Arabic language pack is incomplete or loses placeholders."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
BASE = yaml.safe_load((ROOT / "lng_tmpl" / "_base.yml").read_text(encoding="utf-8"))
ARABIC_PATH = ROOT / "lng_src" / "Arabic.yml"
FONT_PATH = ROOT / "lng_src" / "thirdparty" / "font_Arabic.ttf"

if not ARABIC_PATH.is_file() or not FONT_PATH.is_file() or FONT_PATH.stat().st_size == 0:
    raise SystemExit("Arabic source or Arabic font is missing; make clean must preserve tracked language assets")

arabic = yaml.safe_load(ARABIC_PATH.read_text(encoding="utf-8"))
base_strings = {item["label"]: item["string"] for item in BASE["gui_strings"]}
translations = arabic.get("translations", {})
missing = sorted(set(base_strings) - set(translations))
extra = sorted(set(translations) - set(base_strings) - {"ON", "OFF", "YES", "NO"})
untranslated = sorted(
    key for key, value in translations.items()
    if isinstance(value, list) and value and value[0] in {"untranslated", "same"}
)
empty = sorted(key for key, value in translations.items() if not isinstance(value, str) or not value.strip())
wrong_locale = translations.get("LOCALE") not in {"Arabic", "العربية"}
latin_only = sorted(
    key for key, value in translations.items()
    if key != "LOCALE" and isinstance(value, str)
    and not re.search(r"[\u0600-\u06FF]", value)
)

def placeholders(value: str) -> list[str]:
    return re.findall(r"%(?:[-+#0-9.*]*[hlzjtL]*)?[diuoxXfFeEgGaAcsp]", value)

placeholder_mismatches = []
for key, original in base_strings.items():
    translated = translations.get(key)
    if isinstance(translated, list):
        translated = translated[-1].get("original", "") if translated else ""
    if isinstance(translated, str) and placeholders(original) != placeholders(translated):
        placeholder_mismatches.append(key)

if missing or extra or untranslated or empty or wrong_locale or latin_only or placeholder_mismatches:
    raise SystemExit(
        "Arabic OPL translation check failed: "
        f"missing={missing}, extra={extra}, untranslated={untranslated}, "
        f"empty={empty}, wrong_locale={wrong_locale}, latin_only={latin_only}, "
        f"placeholder_mismatches={placeholder_mismatches}"
    )

print(
    f"Arabic OPL translation: {len(base_strings)}/{len(base_strings)} strings, "
    "0 untranslated, no English-only entries, placeholders preserved, bundled font present"
)
