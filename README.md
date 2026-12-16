# pyxbrz-scaler

A command-line wrapper for scaling pixel-art images with xBRZ.

## Install and run

After a compatible wheel is published, install it with:

```powershell
python -m pip install pyxbrz-scaler
```

Wheels include the native xBRZ library for their operating system and
architecture. Then run the installed command:

```powershell
pyxbrz --input input.png --output output.png --scale 3
```

The package requires Python 3.11 or newer. If pip reports that no compatible
wheel is available, that platform does not yet have a published build.

One input image produces the exact output file path specified with `--output`.
Multiple inputs or a directory input produce an output directory; each image is
saved as `<original-name>_<scale>x<extension>` (for example, `sprite_3x.png`).
Use `--recursive` to search directories recursively and
`--workers` to set the maximum number of processes for batch scaling.

The default `rgb` color format ignores alpha. Select `--color-fmt argb` to
preserve and process transparency. Supported image extensions are PNG, JPEG,
WebP, BMP, and TGA.

## Local development

Install the package in editable mode with its build tools, then build the native
library in the location searched by the source checkout:

```powershell
python -m pip install -e ".[dev]"
cmake -S xbrz_wrapper -B build/native
cmake --build build/native --config Release
pyxbrz --input input.png --output output.png --scale 3
```

Running unit tests:

```powershell
python -m unittest discover -s tests -v
```

Build a wheel locally with:

```powershell
python -m build --wheel
```

This invokes CMake and places the native library in the wheel. The generated
wheel is platform-specific; build it on each target platform and architecture.
To test a wheel, install it into a clean environment with
`python -m pip install .\dist\<wheel-name>.whl`, then run `pyxbrz --help` and a
small image through the scaler.

## Licensing

The upstream xBRZ sources in `xbrz_wrapper/` are distributed under GNU GPL
version 3. Retain their copyright and license notices. `COPYING` contains the
complete GPLv3 text. The upstream files also include a special linking
exception limited to MAME, FreeFileSync, Snes9x, and ePSXe. That exception does
not cover pyxbrz.

The native `Scale.cpp`/`Scale.h` binding is distributed under GPL-3.0-only
because it is built and linked with xBRZ. The MIT license in `LICENSE` applies
to project-authored files outside `xbrz_wrapper/`, it does not replace the GPL
terms for the native library or a distribution combining it with the scaler.
When distributing the combined application, follow the GPLv3 requirements,
including providing the corresponding source and license notices.
