import ctypes
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pyxbrz import cli as xbrz_scaler


class NearestNeighborScale:
    """Small ctypes-compatible stand-in for the native scaler in unit tests."""

    argtypes = None
    restype = None

    def __call__(
        self, factor, source, target, width, height, _color_format, _y_first, _y_last
    ):
        source_pixels = ctypes.cast(source, ctypes.POINTER(ctypes.c_uint32))
        target_pixels = ctypes.cast(target, ctypes.POINTER(ctypes.c_uint32))
        for y in range(height):
            for x in range(width):
                pixel = source_pixels[y * width + x]
                for dy in range(factor):
                    for dx in range(factor):
                        target_index = (
                            (y * factor + dy) * (width * factor) + x * factor + dx
                        )
                        target_pixels[target_index] = pixel


class FakeLibrary:
    def __init__(self):
        self.Scale = NearestNeighborScale()


class XbrzScalerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.original_library = xbrz_scaler._LIBRARY
        xbrz_scaler._LIBRARY = FakeLibrary()

    def tearDown(self):
        xbrz_scaler._LIBRARY = self.original_library
        self.temp_dir.cleanup()

    def create_image(self, path, color=(18, 52, 86, 127)):
        Image.new("RGBA", (1, 1), color).save(path)
        return path

    def test_argb_scale_preserves_channel_order_and_alpha(self):
        source = self.create_image(self.root / "source.png")
        output = self.root / "scaled.png"

        xbrz_scaler.save_scaled(source, output, 2, "argb")

        with Image.open(output) as scaled:
            self.assertEqual(scaled.size, (2, 2))
            self.assertEqual(scaled.mode, "RGBA")
            self.assertEqual(scaled.getpixel((0, 0)), (18, 52, 86, 127))

    def test_rgb_scale_ignores_source_alpha(self):
        source = self.create_image(self.root / "source.png")
        output = self.root / "scaled.png"

        xbrz_scaler.save_scaled(source, output, 2, "rgb")

        with Image.open(output) as scaled:
            self.assertEqual(scaled.mode, "RGB")
            self.assertEqual(scaled.getpixel((0, 0)), (18, 52, 86))

    def test_directory_input_with_one_image_still_uses_output_directory(self):
        input_dir = self.root / "input"
        input_dir.mkdir()
        image = self.create_image(input_dir / "icon.png")
        files = xbrz_scaler.collect_input_files([str(input_dir)], recursive=False)

        outputs = xbrz_scaler.build_output_paths(
            [str(input_dir)], [str(path) for path in files], self.root / "output", 3
        )

        self.assertEqual(outputs, [self.root / "output" / "icon_3x.png"])
        self.assertNotEqual(outputs[0], image)

    def test_single_file_input_requires_image_output_extension(self):
        source = self.create_image(self.root / "source.png")

        with self.assertRaisesRegex(ValueError, "Output file must use"):
            xbrz_scaler.build_output_paths(
                [str(source)], [str(source)], self.root / "output", 2
            )

    def test_duplicate_basenames_are_rejected_for_batch_output(self):
        first_dir = self.root / "first"
        second_dir = self.root / "second"
        first_dir.mkdir()
        second_dir.mkdir()
        first = self.create_image(first_dir / "icon.png")
        second = self.create_image(second_dir / "icon.png")

        with self.assertRaisesRegex(ValueError, "same output filename"):
            xbrz_scaler.build_output_paths(
                [str(first), str(second)],
                [str(first), str(second)],
                self.root / "output",
                2,
            )

    def test_empty_directory_input_is_reported(self):
        input_dir = self.root / "empty"
        input_dir.mkdir()

        with self.assertRaisesRegex(ValueError, "No supported image files"):
            xbrz_scaler.collect_input_files([input_dir], recursive=False)

    def test_single_file_output_keeps_exact_requested_path(self):
        source = self.create_image(self.root / "source.png")
        output = self.root / "custom.webp"

        self.assertEqual(
            xbrz_scaler.build_output_paths(
                [str(source)], [str(source)], output, 2
            ),
            [output],
        )

    def test_batch_cli_uses_pool_and_writes_suffixed_outputs(self):
        first = self.create_image(self.root / "first.png")
        second = self.create_image(self.root / "second.png")
        output_dir = self.root / "output"
        pool_calls = []

        class SynchronousPool:
            def __init__(self, processes, initializer, initargs):
                pool_calls.append(processes)
                initializer(*initargs)

            def __enter__(self):
                return self

            def __exit__(self, _exc_type, _exc_value, _traceback):
                return False

            def starmap(self, function, tasks):
                return [function(*task) for task in tasks]

        with (
            patch.object(xbrz_scaler, "Pool", SynchronousPool),
            patch.object(
                xbrz_scaler, "find_xbrz_library", return_value=self.root / "fake.dll"
            ),
            patch.object(
                xbrz_scaler, "load_xbrz_library", return_value=FakeLibrary()
            ),
        ):
            result = xbrz_scaler.main(
                [
                    "--input",
                    str(first),
                    str(second),
                    "--output",
                    str(output_dir),
                    "--scale",
                    "2",
                    "--workers",
                    "8",
                ]
            )

        self.assertEqual(result, 0)
        self.assertEqual(pool_calls, [2])
        self.assertTrue((output_dir / "first_2x.png").is_file())
        self.assertTrue((output_dir / "second_2x.png").is_file())

    def test_save_scaled_rejects_out_of_range_scale_factor(self):
        source = self.create_image(self.root / "source.png")

        with self.assertRaisesRegex(ValueError, "between 1 and 6"):
            xbrz_scaler.save_scaled(source, self.root / "scaled.png", 7, "rgb")

    def test_find_xbrz_library_finds_bundled_platform_library(self):
        package_dir = self.root / "pyxbrz"
        native_dir = package_dir / "_native"
        native_dir.mkdir(parents=True)
        library = native_dir / "xbrz.dll"
        library.touch()

        with (
            patch.object(xbrz_scaler, "__file__", str(package_dir / "cli.py")),
            patch.object(xbrz_scaler.platform, "system", return_value="Windows"),
        ):
            self.assertEqual(xbrz_scaler.find_xbrz_library(), library)

    def test_find_xbrz_library_finds_local_cmake_build(self):
        project_root = self.root / "project"
        package_dir = project_root / "src" / "pyxbrz"
        library_dir = project_root / "build" / "native"
        library_dir.mkdir(parents=True)
        (project_root / "xbrz_wrapper").mkdir()
        library = library_dir / "libxbrz.so"
        library.touch()

        with (
            patch.object(xbrz_scaler, "__file__", str(package_dir / "cli.py")),
            patch.object(xbrz_scaler.platform, "system", return_value="Linux"),
        ):
            self.assertEqual(xbrz_scaler.find_xbrz_library(), library)


if __name__ == "__main__":
    unittest.main()
