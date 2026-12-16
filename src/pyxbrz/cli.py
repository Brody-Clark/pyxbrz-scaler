"""Command-line image scaling with the native xBRZ wrapper."""

import argparse
import ctypes
import glob
import logging
import os
import platform
from multiprocessing import Pool
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, UnidentifiedImageError

GLOB_CHARS = set("*?[")
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tga"}
COLOR_FORMATS = {"rgb": 0, "argb": 1}
LOGGER = logging.getLogger("xbrz_scaler")
_LIBRARY = None


def find_xbrz_library() -> Path:
    """Find the xBRZ library."""
    library_names = {
        "Windows": ("xbrz.dll",),
        "Darwin": ("libxbrz.dylib", "xbrz.dylib"),
    }.get(platform.system(), ("libxbrz.so", "xbrz.so"))
    package_dir = Path(__file__).resolve().parent
    project_root = package_dir.parent.parent
    search_roots = [package_dir / "_native", package_dir / "xbrz"]
    if (project_root / "xbrz_wrapper").is_dir():
        search_roots.extend(
            [
                project_root / "src" / "xbrz",
                project_root / "build" / "native",
                project_root / "xbrz_wrapper" / "build",
            ]
        )
    supported_names = {name.lower() for name in library_names}

    for root in search_roots:
        if root.is_dir():
            matches = sorted(
                path
                for path in root.rglob("*")
                if path.is_file() and path.name.lower() in supported_names
            )
            if matches:
                return matches[0]

    searched = ", ".join(str(root) for root in search_roots)
    raise FileNotFoundError(
        f"No xBRZ shared library ({', '.join(library_names)}) was found. "
        f"Install a platform wheel or build the wrapper; searched: {searched}"
    )


def configure_library(library):
    """Declare the native Scale function's ctypes interface."""
    library.Scale.argtypes = [
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
    ]
    library.Scale.restype = None
    return library


def load_xbrz_library(library_path: Path | None = None):
    """Load and configure the native xBRZ shared library."""
    path = library_path or find_xbrz_library()
    try:
        return configure_library(ctypes.CDLL(str(path)))
    except OSError as exc:
        raise OSError(f"Could not load xBRZ library at {path}: {exc}") from exc


def initialize_worker(library_path: str) -> None:
    """Load the native library inside a multiprocessing worker."""
    global _LIBRARY
    _LIBRARY = load_xbrz_library(Path(library_path))


def _validate_image_file(path: Path) -> Path:
    if path.suffix.lower() not in IMAGE_EXTS:
        raise ValueError(f"Unsupported image extension: {path.suffix or path}")
    return path


def collect_input_files(inputs: Sequence[str], recursive: bool) -> list[Path]:
    """Validate input paths or globs and return supported images in deterministic order."""
    files: list[Path] = []
    seen: set[Path] = set()

    def add_file(candidate: Path) -> None:
        resolved = candidate.resolve()
        if resolved not in seen:
            seen.add(resolved)
            files.append(candidate)

    for raw in inputs:
        path = Path(raw)
        if path.exists():
            if path.is_file():
                add_file(_validate_image_file(path))
            elif path.is_dir():
                iterator = path.rglob("*") if recursive else path.iterdir()
                matched = sorted(
                    item
                    for item in iterator
                    if item.is_file() and item.suffix.lower() in IMAGE_EXTS
                )
                for item in matched:
                    add_file(item)
            else:
                raise ValueError(f"Input is neither a file nor a directory: {path}")
        elif any(ch in raw for ch in GLOB_CHARS):
            matches = sorted(
                Path(match) for match in glob.glob(raw, recursive=recursive)
            )
            file_matches = [m for m in matches if m.is_file()]
            if not file_matches:
                raise FileNotFoundError(f"No files matched glob pattern: {raw}")
            for match in file_matches:
                add_file(_validate_image_file(match))
        else:
            raise FileNotFoundError(f"Input not found: {raw}")

    if len(files) == 0:
        raise ValueError("No supported image files")
    return files


def build_output_paths(
    inputs: Sequence[str],
    input_files: Sequence[str],
    output: Path,
    scale_factor: int,
) -> list[Path]:
    """Choose a single-file output or suffixed output paths in a directory."""
    single_file_input = len(inputs) == 1 and Path(inputs[0]).is_file()
    if single_file_input:
        if output.exists() and output.is_dir():
            raise ValueError("Output must be an image file when the input is a file.")
        if output.suffix.lower() not in IMAGE_EXTS:
            raise ValueError(
                f"Output file must use one of these extensions: {', '.join(sorted(IMAGE_EXTS))}"
            )
        if output.resolve() == Path(inputs[0]).resolve():
            raise ValueError("Output file must not overwrite the input image.")
        return [output]

    if output.exists() and not output.is_dir():
        raise ValueError(
            "Output must be a directory for multiple files or directory input."
        )

    output_paths = [None]*len(input_files)
    for i, source in enumerate(input_files):
        path = Path(source)
        output_paths[i] = output / f"{path.stem}_{scale_factor}x{path.suffix}"

    normalized = [os.path.normcase(str(path.resolve())) for path in output_paths]
    if len(set(normalized)) != len(normalized):
        raise ValueError(
            "Multiple inputs would produce the same output filename; "
            "use separate output directories or rename the colliding inputs."
        )
    return output_paths


def image_to_uint32(image: Image.Image, color_format: str) -> np.ndarray:
    """Convert an image to xBRZ's packed 0xAARRGGBB/0x00RRGGBB pixels."""
    mode = "RGBA" if color_format == "argb" else "RGB"
    pixels = np.asarray(image.convert(mode), dtype=np.uint8)
    packed = (
        (pixels[..., 0].astype(np.uint32) << 16)
        | (pixels[..., 1].astype(np.uint32) << 8)
        | pixels[..., 2].astype(np.uint32)
    )
    if color_format == "argb":
        packed |= pixels[..., 3].astype(np.uint32) << 24
    return np.ascontiguousarray(packed)


def uint32_to_image(
    pixels: np.ndarray, width: int, height: int, color_format: str
) -> Image.Image:
    """Convert xBRZ packed pixels to a Pillow RGB or RGBA image."""
    packed = pixels.reshape((height, width))
    channels = [
        ((packed >> 16) & 0xFF).astype(np.uint8),
        ((packed >> 8) & 0xFF).astype(np.uint8),
        (packed & 0xFF).astype(np.uint8),
    ]
    if color_format == "argb":
        channels.append(((packed >> 24) & 0xFF).astype(np.uint8))
    return Image.fromarray(np.stack(channels, axis=-1))


def save_scaled(
    input_file: Path,
    output_file: Path,
    scale_factor: int,
    color_format: str,
) -> str:
    """Read, scale, and save one image; suitable for Pool.starmap."""
    global _LIBRARY
    if color_format not in COLOR_FORMATS:
        raise ValueError(f"Unsupported color format: {color_format}")
    if scale_factor not in range(1, 7):
        raise ValueError("Scale factor must be between 1 and 6.")
    if _LIBRARY is None:
        _LIBRARY = load_xbrz_library()

    try:
        with Image.open(input_file) as image:
            source_width, source_height = image.size
            source_pixels = image_to_uint32(image, color_format)
    except (OSError, UnidentifiedImageError, ValueError) as exc:
        LOGGER.error("Unable to read image %s: %s", input_file, exc)
        raise

    if source_width > np.iinfo(np.int32).max or source_height > np.iinfo(np.int32).max:
        raise ValueError(f"Image dimensions exceed the native API limits: {input_file}")
    if source_width == 0 or source_height == 0:
        raise ValueError(f"Image has empty dimensions: {input_file}")

    scaled_width = source_width * scale_factor
    scaled_height = source_height * scale_factor
    output_pixels = np.empty((scaled_height, scaled_width), dtype=np.uint32)
    source_pointer = source_pixels.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32))
    output_pointer = output_pixels.ctypes.data_as(ctypes.POINTER(ctypes.c_uint32))

    try:
        _LIBRARY.Scale(
            scale_factor,
            source_pointer,
            output_pointer,
            source_width,
            source_height,
            COLOR_FORMATS[color_format],
            0,
            source_height,
        )
        scaled_image = uint32_to_image(
            output_pixels, scaled_width, scaled_height, color_format
        )
        output_file.parent.mkdir(parents=True, exist_ok=True)
        scaled_image.save(output_file)
    except OSError as exc:
        LOGGER.error("Unable to scale %s to %s: %s", input_file, output_file, exc)
        raise

    LOGGER.info("Scaled %s -> %s (%dx)", input_file, output_file, scale_factor)
    return str(output_file)


def positive_int(value: str) -> int:
    """Parse a positive integer argument."""
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def create_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(description="Scale pixel art images with xBRZ.")
    parser.add_argument(
        "--input",
        "-i",
        type=str,
        nargs="+",
        required=True,
        help="One or more image files or directories to scale.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        required=True,
        help="Output image for one file input or output directory otherwise.",
    )
    parser.add_argument(
        "--scale",
        "-sc",
        type=int,
        choices=range(1, 7),
        default=2,
        help="Scale factor 1-6 (default: 2).",
    )
    parser.add_argument(
        "--color-fmt",
        "-cf",
        choices=tuple(COLOR_FORMATS),
        default="rgb",
        help="Color format: rgb ignores alpha, argb preserves it (default: rgb).",
    )
    parser.add_argument(
        "--recursive",
        "-r",
        action="store_true",
        help="Recurse into subdirectories when an input path is a directory.",
    )
    parser.add_argument(
        "--workers",
        type=positive_int,
        default=os.cpu_count() or 1,
        help="Maximum worker processes for batch inputs (default: CPU count).",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable debug logging."
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command-line scaler and return an exit status."""
    parser = create_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    try:
        input_files = collect_input_files(args.input, args.recursive)
        output_files = build_output_paths(
            args.input, input_files, args.output, args.scale
        )
        library_path = find_xbrz_library()
        global _LIBRARY
        _LIBRARY = load_xbrz_library(library_path)

        tasks = [
            (source, target, args.scale, args.color_fmt)
            for source, target in zip(input_files, output_files)
        ]
        if len(tasks) == 1:
            save_scaled(*tasks[0])
        else:
            worker_count = min(args.workers, len(tasks))
            LOGGER.info("Scaling %d images with %d workers.", len(tasks), worker_count)
            with Pool(
                processes=worker_count,
                initializer=initialize_worker,
                initargs=(str(library_path),),
            ) as pool:
                pool.starmap(save_scaled, tasks)
            LOGGER.info("Finished")
    except (OSError, ValueError) as exc:
        LOGGER.error("%s", exc)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
