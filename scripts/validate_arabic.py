#!/usr/bin/env python3
"""Validate UTF-8 Arabic language assets, shaping, font glyphs and NULD integration."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import struct
import sys

import yaml

ROOT = Path(__file__).resolve().parent.parent
BASE_PATH = ROOT / "lng_tmpl" / "_base.yml"
ARABIC_PATH = ROOT / "lng_src" / "Arabic.yml"
FONT_PATH = ROOT / "lng_src" / "thirdparty" / "font_Arabic.ttf"
SHAPER_PATH = ROOT / "src" / "arabic_shaper.c"
SHAPER_HEADER = ROOT / "include" / "arabic_shaper.h"
FONT_SOURCE = ROOT / "src" / "fntsys.c"
THEMES_SOURCE = ROOT / "src" / "themes.c"
OPL_SOURCE = ROOT / "src" / "opl.c"
MAKEFILE = ROOT / "Makefile"
LICENSE = ROOT / "misc" / "DEJAVU_FONT_LICENSE.txt"
TEST_SOURCE = ROOT / "tests" / "test_arabic_shaper.c"
PLACEHOLDER_RE = re.compile(r"%(?:[0-9]+\\$)?[-+#0 ]*[0-9]*(?:\\.[0-9]+)?[hlLzjt]*[diuoxXfFeEgGaAcspn]")


def u16(data: bytes, offset: int) -> int:
    return struct.unpack_from(">H", data, offset)[0]


def i16(data: bytes, offset: int) -> int:
    return struct.unpack_from(">h", data, offset)[0]


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def ttf_cmap_codepoints(path: Path) -> set[int]:
    data = path.read_bytes()
    if len(data) < 12 or data[:4] not in (b"\\x00\\x01\\x00\\x00", b"true"):
        raise ValueError("Arabic font is not a valid TrueType file")

    num_tables = u16(data, 4)
    tables: dict[str, tuple[int, int]] = {}
    for index in range(num_tables):
        pos = 12 + index * 16
        tag = data[pos:pos + 4].decode("ascii", errors="replace")
        offset, length = u32(data, pos + 8), u32(data, pos + 12)
        if offset + length > len(data):
            raise ValueError(f"Font table {tag} extends beyond the TTF file")
        tables[tag] = (offset, length)

    if "cmap" not in tables:
        raise ValueError("Arabic font has no cmap table")
    cmap_offset, cmap_length = tables["cmap"]
    if cmap_offset + cmap_length > len(data):
        raise ValueError("Font cmap table is out of bounds")

    record_count = u16(data, cmap_offset + 2)
    mapped: set[int] = set()
    for index in range(record_count):
        rec = cmap_offset + 4 + index * 8
        subtable = cmap_offset + u32(data, rec + 4)
        fmt = u16(data, subtable)
        if fmt == 12:
            for group in range(u32(data, subtable + 12)):
                pos = subtable + 16 + group * 12
                first, last = u32(data, pos), u32(data, pos + 4)
                if last - first <= 0x10000:
                    mapped.update(range(first, last + 1))
        elif fmt == 4:
            seg_count = u16(data, subtable + 6) // 2
            end_base = subtable + 14
            start_base = end_base + 2 * seg_count + 2
            delta_base = start_base + 2 * seg_count
            range_base = delta_base + 2 * seg_count
            for seg in range(seg_count):
                start_code = u16(data, start_base + seg * 2)
                end_code = u16(data, end_base + seg * 2)
                if start_code == 0xFFFF or end_code < start_code:
                    continue
                delta = i16(data, delta_base + seg * 2)
                range_pos = range_base + seg * 2
                range_offset = u16(data, range_pos)
                for cp in range(start_code, end_code + 1):
                    if range_offset == 0:
                        glyph_id = (cp + delta) & 0xFFFF
                    else:
                        glyph_pos = range_pos + range_offset + 2 * (cp - start_code)
                        glyph_id = u16(data, glyph_pos)
                        if glyph_id:
                            glyph_id = (glyph_id + delta) & 0xFFFF
                    if glyph_id:
                        mapped.add(cp)
    return mapped


def duplicate_values(values: list[str]) -> list[str]:
    seen: set[str] = set()
    duplicates: list[str] = []
    for value in values:
        if value in seen:
            duplicates.append(value)
        seen.add(value)
    return duplicates


def main() -> int:
    required_files = [
        BASE_PATH, ARABIC_PATH, FONT_PATH, SHAPER_PATH, SHAPER_HEADER,
        FONT_SOURCE, THEMES_SOURCE, OPL_SOURCE, MAKEFILE, LICENSE, TEST_SOURCE
    ]
    missing_files = [str(path.relative_to(ROOT)) for path in required_files if not path.is_file()]
    if missing_files:
        print("Arabic validation failed; missing files: " + ", ".join(missing_files), file=sys.stderr)
        return 1

    try:
        base = yaml.safe_load(BASE_PATH.read_text(encoding="utf-8"))
        arabic = yaml.safe_load(ARABIC_PATH.read_text(encoding="utf-8"))
    except (UnicodeError, yaml.YAMLError) as error:
        print(f"Arabic YAML UTF-8/YAML parse error: {error}", file=sys.stderr)
        return 1

    entries = base.get("gui_strings", [])
    labels = [entry["label"] for entry in entries]
    base_strings = {entry["label"]: entry["string"] for entry in entries}
    translations = arabic.get("translations", {})
    missing = sorted(set(base_strings) - set(translations))
    extra = sorted(set(translations) - set(base_strings))
    empty = sorted(key for key, value in translations.items()
                   if not isinstance(value, str) or not value.strip())
    untranslated = sorted(key for key, value in translations.items()
                          if isinstance(value, list) or value is None)
    duplicates = duplicate_values(labels)
    wrong_locale = translations.get("LOCALE") not in {"Arabic", "العربية"}
    no_arabic = sorted(
        key for key, value in translations.items()
        if key != "LOCALE" and isinstance(value, str)
        and not re.search(r"[\\u0600-\\u06FF\\u0750-\\u077F\\u08A0-\\u08FF]", value)
    )
    placeholder_mismatches = sorted(
        key for key, source in base_strings.items()
        if isinstance(translations.get(key), str)
        and Counter(PLACEHOLDER_RE.findall(source)) != Counter(PLACEHOLDER_RE.findall(translations[key]))
    )

    cmap = ttf_cmap_codepoints(FONT_PATH)
    translated_codepoints = {
        ord(char) for value in translations.values() if isinstance(value, str)
        for char in value if not char.isspace()
    }
    missing_translation_glyphs = sorted(translated_codepoints - cmap)
    missing_ascii_glyphs = sorted(set(range(0x20, 0x7F)) - cmap)

    shaper_text = SHAPER_PATH.read_text(encoding="utf-8")
    form_codepoints: set[int] = set()
    for table_name in ("gArabicForms", "gLamAlefForms"):
        match = re.search(
            rf"static const [^;]+{table_name}\\[\\] = \\{{(.*?)\\n\\}};",
            shaper_text, re.DOTALL
        )
        if not match:
            print(f"Arabic shaping table {table_name} is missing", file=sys.stderr)
            return 1
        form_codepoints.update(
            int(value, 16) for value in re.findall(r"0x([0-9A-Fa-f]{4,6})", match.group(1))
        )
    missing_form_glyphs = sorted(form_codepoints - cmap)

    font_source = FONT_SOURCE.read_text(encoding="utf-8")
    theme_source = THEMES_SOURCE.read_text(encoding="utf-8")
    opl_source = OPL_SOURCE.read_text(encoding="utf-8")
    make_source = MAKEFILE.read_text(encoding="utf-8")
    license_text = LICENSE.read_text(encoding="utf-8")

    renderer_hooked = (
        '#include "include/arabic_shaper.h"' in font_source
        and font_source.count("arabicShapeUtf8(") >= 2
    )
    rtl_enabled = re.search(r"(?m)^RTL\\s*\\?=\\s*1\\s*$", make_source) is not None
    shaper_built = "arabic_shaper.o" in make_source
    nuld_font_preserved = "ps5ApplyLocaleFonts();" in theme_source and "font_Arabic_raw" in theme_source
    nuld_draw_enabled = "int gPS5Mode = 1;" in opl_source and "drawPS5Launcher(menu, item, elem);" in theme_source
    arabic_alpha_enabled = "gPS5ArabicAlphabet" in theme_source and "ps5FirstUtf8Codepoint" in theme_source
    localized_ids = set(re.findall(r"_l\\(_STR_([A-Z0-9_]+)\\)", theme_source))
    missing_ui_ids = sorted(localized_ids - set(base_strings))
    nuld_localized = all(
        marker in theme_source for marker in (
            "_l(_STR_PS5_GAMES)", "_l(_STR_PS5_NO_GAMES)",
            "_l(_STR_PS5_SMB_SETTINGS)", "_l(_STR_PS5_DEVICE_USB)"
        )
    ) and not missing_ui_ids

    main_pos = opl_source.find("int main(")
    main_source = opl_source[main_pos:] if main_pos >= 0 else ""
    deferred_init_pos = main_source.find("&deferredInit")
    deferred_audio_pos = main_source.find("&deferredAudioInit")
    startup_queue_ok = deferred_init_pos >= 0 and deferred_audio_pos > deferred_init_pos

    deferred_pos = opl_source.find("static void deferredInit(void)")
    deferred_end = opl_source.find("static void deferredAudioInit(void)", deferred_pos)
    deferred = opl_source[deferred_pos:deferred_end] if deferred_pos >= 0 and deferred_end >= 0 else ""
    menu_before_intro_done = (
        deferred.find("GUI_OP_SELECT_MENU") >= 0
        and deferred.find("GUI_INIT_DONE") > deferred.find("GUI_OP_SELECT_MENU")
    )
    license_ok = (
        "Bitstream Vera License" in license_text
        and "Permission is hereby granted" in license_text
    )

    errors = []
    for label, values in [
        ("missing translation keys", missing), ("extra translation keys", extra),
        ("duplicate base labels", duplicates), ("empty/untranslated entries", empty + untranslated),
        ("entries without Arabic script", no_arabic),
        ("placeholder mismatches", placeholder_mismatches),
        ("missing translated glyphs", [f"U+{cp:04X}" for cp in missing_translation_glyphs]),
        ("missing ASCII glyphs", [f"U+{cp:04X}" for cp in missing_ascii_glyphs]),
        ("missing contextual-form glyphs", [f"U+{cp:04X}" for cp in missing_form_glyphs]),
        ("missing NULD language IDs", missing_ui_ids),
    ]:
        if values:
            errors.append(f"{label}: {values[:60]}")
    if wrong_locale:
        errors.append(f"wrong locale value: {translations.get('LOCALE')!r}")
    if not rtl_enabled:
        errors.append("Makefile does not default to RTL=1")
    if not shaper_built:
        errors.append("arabic_shaper.o is not linked into the frontend")
    if not renderer_hooked:
        errors.append("font renderer and dimensions are not connected to the Arabic shaper")
    if not nuld_font_preserved:
        errors.append("NULD font manager overwrites or ignores the selected Arabic font")
    if not nuld_draw_enabled:
        errors.append("NULD launcher is not enabled/routed by the active list renderer")
    if not arabic_alpha_enabled:
        errors.append("Arabic alphabet navigation is not enabled")
    if not nuld_localized:
        errors.append("NULD labels are not connected to the Arabic translation table")
    if not startup_queue_ok or not menu_before_intro_done:
        errors.append("startup sequence can end the splash before the game list is selected")
    if not license_ok:
        errors.append("bundled DejaVu license notice is missing")

    if errors:
        print("Full Arabic/NULD validation failed:", file=sys.stderr)
        for error in errors:
            print(" - " + error, file=sys.stderr)
        return 1

    print(
        f"Arabic/NULD validation OK: {len(base_strings)} language keys, "
        f"{len(translated_codepoints)} translated codepoints, {len(form_codepoints)} shaping forms, "
        f"{len(cmap)} font cmap entries; RTL and NULD integration enabled."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
