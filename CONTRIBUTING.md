# Contributing

## Local development

This project requires Python 3.11 or newer, CMake, and a C++17 compiler. First, install the package in
editable mode with its build tools, then build the native library in the
location searched by the source checkout:

```sh
python -m pip install -e ".[dev]"
cmake -S xbrz_wrapper -B build/native
cmake --build build/native --config Release
pyxbrz --input input.png --output output.png --scale 3
```

Run the unit tests with:

```sh
python -m unittest discover -s tests -v
```

Build a wheel locally with:

```sh
python -m build --wheel
```

This invokes CMake and places the native library in the platform-specific wheel.
To test it, install the wheel from `dist` into a clean environment, then run
`pyxbrz --help` to validate it runs, then test an image through the scaler.

## Publishing

GitHub environments named `testpypi` and `pypi` are configured for publishing to TestPypi and Pypi. 
To publish a release, set the version in `pyproject.toml`, commit it, and push a matching semantic
version tag to GitHub:

```sh
git tag v0.1.0
git push origin v0.1.0
```

All published tags must start with `v`. Prerelease tags such as `v1.2.3-rc.1` are
supported when they normalize to the package version under Python's versioning
rules. The tag workflow builds wheels
and a source distribution, publishes them to TestPyPI, and stores the same
files and their checksums in a GitHub Release. Wait for that workflow to finish
successfully before promoting.

To publish to PyPI, run **Build and publish Python package** manually from the
Actions tab and enter the existing tag (with or without `v`). The workflow
verifies and promotes the stored release files.