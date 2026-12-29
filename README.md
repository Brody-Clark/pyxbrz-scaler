# pyxbrz-scaler

A command-line tool for scaling pixel-art images with xBRZ. It wraps the native
xBRZ library to enlarge sprites while preserving sharp edges.

## Getting started

Python 3.11 or newer is required. After a compatible wheel is published,
install the package with:

```sh
python -m pip install pyxbrz-scaler
```

Wheels include the native xBRZ library for their operating system and
architecture. If pip reports that no compatible wheel is available, that
platform does not yet have a published build.

To scale an image by a factor of three:

```sh
pyxbrz --input input.png --output output.png --scale 3
```

## Usage

The scale factor can be 1 through 6 and defaults to 2. A single input image
produces the exact output file specified with `--output`. Multiple inputs or a
directory input produce an output directory and each image is saved as
`<original-name>_<scale>x<extension>` (e.g., `sprite_3x.png`).

For example, process images in a directory named `sprites\` with its subdirectories and save outputs to `scaled\`:

```sh
pyxbrz --input sprites --output scaled --scale 3 --recursive --color-fmt argb
```

The default `rgb` color format ignores alpha. The `--color-fmt argb` option preserves and
processes transparency. Supported formats are PNG, JPEG, WebP, BMP, and TGA.
The `--workers` param can be used to set the maximum number of processes for batch scaling.

Run `pyxbrz --help` for all options. 

## Contributing

Pull requests are restricted to authorized contributors. Please open an issue to discuss proposed changes or improvements.
For development and publishing instructions, see [CONTRIBUTING.md](CONTRIBUTING.md).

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
