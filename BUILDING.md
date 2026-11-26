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

The standard build downloads the pinned lwNBD dependency, compiles the Arabic
translation, converts that translation and the Arabic TTF font into embedded
C assets, and links both assets into the PS2 executable.

Expected outputs include:

- `PS2L.ELF` — packed OPL executable with the Arabic translation and font embedded.
- `lng/lang_Arabic.lng` — intermediate generated translation used during compilation.

## Installing the Arabic language

Copy only `PS2L.ELF` to the location from which OPL is launched. The Arabic
translation and font are built into the executable; no language or font files
need to be installed on the memory card.

When no language preference has been saved yet, OPL automatically selects
Arabic. An existing saved language preference is always respected.
