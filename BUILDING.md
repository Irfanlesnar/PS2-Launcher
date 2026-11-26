# Building OPL

## Requirements

- A working PS2DEV/PS2SDK toolchain with gsKit.
- Git and GNU Make.
- Python 3 and PyYAML. Install the Python dependency with:

```sh
python3 -m pip install -r requirements-build.txt
```

On Alpine Linux, the distribution package `py3-yaml` can be used instead.

## Build

From the repository root, run:

```sh
make
```

The standard build downloads the pinned lwNBD dependency and generates the language files before compiling OPL. RTL support is enabled by default for the Arabic interface.

Expected outputs include:

- `PS2L.ELF` — packed OPL executable.
- `lng/lang_Arabic.lng` — compiled Arabic translation.
- `lng_src/thirdparty/font_Arabic.ttf` — Arabic interface font.

## Installing the Arabic language

Copy both `lang_Arabic.lng` and `font_Arabic.ttf` into the OPL folder on the memory card. Keep their names unchanged, then select **العربية** in OPL's display/language settings.
