# pyxbrz-scaler

A command-line wrapper for scaling pixel-art images with xBRZ.

## Build the native wrapper

The Python tool loads the shared library from `src/xbrz/` or the CMake build
directory `xbrz_wrapper/build/`.

```powershell
cmake -S xbrz_wrapper -B xbrz_wrapper/build
cmake --build xbrz_wrapper/build --config Release
```

Install the Python dependencies from `requirements.txt`, then run:

```powershell
python src\xbrz_scaler.py --input input.png --output output.png --scale 3
```

One input image produces the exact output file path specified with `--output`.
Multiple inputs or a directory input produce an output directory; each image is
saved as `<original-name>_xbrz<scale>x<extension>` (for example,
`sprite_xbrz3x.png`). Use `--recursive` to search directories recursively and
`--workers` to set the maximum number of processes for batch scaling.

The default `rgb` color format ignores alpha. Select `--color-fmt argb` to
preserve and process transparency. Supported image extensions are PNG, JPEG,
WebP, BMP, and TGA.

Run the unit tests with:

```powershell
python -m unittest discover -s tests -v
```
