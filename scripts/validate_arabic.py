#!/usr/bin/env python3
"""Validate Arabic OPL translations against the base strings."""
from collections import Counter
from pathlib import Path
import re
import sys

import yaml


BASE_PATH = Path("lng_tmpl/_base.yml")
ARABIC_PATH = Path("lng_src/Arabic.yml")
PLACEHOLDER_RE = re.compile(r"%(?:[0-9]+[$])?[-+#0 ]*[0-9]*(?:[.][0-9]+)?[diuoxXfFeEgGaAcspn]")


def main() -> int:
    with BASE_PATH.open("r", encoding="utf-8") as stream:
        base = yaml.safe_load(stream)
    with ARABIC_PATH.open("r", encoding="utf-8") as stream:
        arabic = yaml.safe_load(stream)

    source_strings = {
        item["label"]: item["string"]
        for item in base["gui_strings"]
    }
    translated_strings = arabic.get("translations", {})
    errors = []

    for key, source in source_strings.items():
        translated = translated_strings.get(key)
        if not isinstance(translated, str) or not translated.strip():
            errors.append(f"{key}: missing or untranslated")
            continue

        source_tokens = Counter(PLACEHOLDER_RE.findall(source))
        translated_tokens = Counter(PLACEHOLDER_RE.findall(translated))
        if source_tokens != translated_tokens:
            errors.append(
                f"{key}: placeholders differ "
                f"(source={sorted(source_tokens.elements())}, "
                f"translation={sorted(translated_tokens.elements())})"
            )

    if errors:
        print("Arabic translation validation failed:", file=sys.stderr)
        for error in errors:
            print(f" - {error}", file=sys.stderr)
        return 1

    print(
        f"Arabic translation OK: {len(source_strings)} strings; "
        "all required entries and format placeholders are preserved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
