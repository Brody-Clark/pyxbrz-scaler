import os
import platform
import ctypes
from pathlib import Path
import argparse
from multiprocessing import Pool
from PIL import Image
import numpy as np

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tga"}


def load_xbrz_library():
    library_name = {
        "Windows": "xbrz.dll",
        "Darwin": "xbrz.dylib",
    }.get(platform.system(), "xbrz.so")
    library_root = os.path.join(os.path.dirname(__file__), "xbrz")
    for root, directories, filenames in os.walk(library_root):
        for filename in filenames:
            if filename.lower() == library_name.lower():
                return ctypes.CDLL(os.path.join(root, filename))
    raise RuntimeError(
        "%s was not found under %s. Build and install the xBRZ library first."
        % (library_name, library_root)
    )

def collect_input_files(inputs: list[Path], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for path in inputs:
        if not path.exists():
            raise FileNotFoundError(f"Input not found: {path}")
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            iterator = path.rglob("*") if recursive else path.iterdir()
            files.extend(
                sorted(
                    p
                    for p in iterator
                    if p.is_file() and p.suffix.lower() in IMAGE_EXTS
                )
            )
    return files


def save_scaled(input_file: Path, output_path: Path, color_format: int):
    # get width, height, and source from image file
    source_pixels = (ctypes.c_uint32 * (width * height)).from_buffer(source)
    scaled_width = width * scale_factor
    scaled_height = height * scale_factor
    output_pixels = (ctypes.c_uint32 * (scaled_width * scaled_height))()
    library.Scale(
        scale_factor,
        source_pixels,
        output_pixels,
        width,
        height,
        color_format,
        0,
        height,
    )
    output_bytes = ctypes.string_at(
        ctypes.addressof(output_pixels), ctypes.sizeof(output_pixels)
    )
    # write to output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="xBRZ image scaler.")

    parser.add_argument(
        "--input",
        "-i",
        type=Path,
        nargs="+",
        required=True,
        help="One or more image files or directories to scale.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        required=True,
        help="Output file path (single image) or output directory (batch/directory).",
    )
    parser.add_argument(
        "--scale",
        "-sc",
        type=int,
        choices=[1, 2, 3, 4, 5, 6],
        default=2,
        help="Scale factor 1-6 (default: 2).",
    )
    parser.add_argument(
        "--color-fmt",
        "-cf",
        choices=["rgb", "argb"],
        default="rgb",
        help="Color format (default: rgb).",
    )
    parser.add_argument(
        "--recursive",
        "-r",
        action="store_true",
        help="Recurse into subdirectories when an input path is a directory.",
    )

    args = parser.parse_args()
    input_files = collect_input_files(args.input, args.recursive)
    output = Path(args.output)
    output_files = []
    if len(input_files) == 1:
        if not bool(output.suffix) or output.suffix.lower().strip() in IMAGE_EXTS:
            raise ValueError(
                f"Output must be a valid file path. Supported file paths include: {IMAGE_EXTS}"
            )
        output.parent.mkdir(parents=True, exist_ok=True)
        output_files.append(output)
    else:
        if bool(output.suffix):
            raise ValueError("Output must be a valid directory.")
        output.mkdir(parents=True, exist_ok=True)
        # TODO: for each input, come up with the output file path and populate output_files

    scale_factor = args.scale
    color_format = args.color_fmt
    library = None
    try:
        library = load_xbrz_library()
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
    except Exception as e:
        raise FileNotFoundError(f"Failed to load library:  {e}")

    with Pool() as pool:
        results = pool.map(save_scaled, input_files, output_files, color_format)
