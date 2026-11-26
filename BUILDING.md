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

The runtime reads language files from the `PS2L` folder on the memory card (`mc?:PS2L`). Copy `lang_Arabic.lng` and `font_Arabic.ttf` directly into that folder, keeping their names unchanged.

See [INSTALL_ARABIC.txt](INSTALL_ARABIC.txt) for the full Arabic installation procedure.

When no language preference has been saved yet, OPL automatically selects Arabic if both language files are installed. An existing saved language preference is always respected.
