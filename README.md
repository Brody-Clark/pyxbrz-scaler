# pyxbrz-scaler

A command-line wrapper for scaling pixel-art images with xBRZ.

## How to Use

### Build the native wrapper

The Python tool loads the shared library from `src/xbrz/` or the CMake build
directory `xbrz_wrapper/build/`.

```powershell
cmake -S xbrz_wrapper -B xbrz_wrapper/build
cmake --build xbrz_wrapper/build --config Release
```

### Install Dependencies

Install the Python dependencies from `requirements.txt`.

```powershell
pip install -r requirements.txt
```

### Run Scaler

Run the scaler on single images, directories, or glob patterns:

```powershell
python src\xbrz_scaler.py --input input.png --output output.png --scale 3
```

One input image produces the exact output file path specified with `--output`.
Multiple inputs or a directory input produce an output directory; each image is
saved as `<original-name>_<scale>x<extension>` (for example, `sprite_3x.png`).
Use `--recursive` to search directories recursively and
`--workers` to set the maximum number of processes for batch scaling.

The default `rgb` color format ignores alpha. Select `--color-fmt argb` to
preserve and process transparency. Supported image extensions are PNG, JPEG,
WebP, BMP, and TGA.

Run the unit tests with:

```powershell
python -m unittest discover -s tests -v
```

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
