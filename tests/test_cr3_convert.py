import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

import cr3_convert


class PathDiscoveryTests(unittest.TestCase):
    def test_collect_inputs_accepts_single_cr3_file(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "IMG_0001.CR3"
            source.write_bytes(b"raw")

            self.assertEqual(cr3_convert.collect_inputs(source, recursive=False), [source])

    def test_collect_inputs_finds_directory_cr3_files_non_recursive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "a.cr3"
            second = root / "b.CR3"
            nested = root / "nested"
            nested.mkdir()
            ignored = nested / "c.cr3"
            first.write_bytes(b"raw")
            second.write_bytes(b"raw")
            ignored.write_bytes(b"raw")

            self.assertEqual(cr3_convert.collect_inputs(root, recursive=False), [first, second])

    def test_build_output_path_uses_source_folder_by_default(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "IMG_0001.CR3"

            self.assertEqual(
                cr3_convert.build_output_path(source, None, "jpg"),
                root / "IMG_0001.jpg",
            )

    def test_build_output_path_uses_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "IMG_0001.CR3"
            out_dir = root / "converted"

            self.assertEqual(
                cr3_convert.build_output_path(source, out_dir, "png"),
                out_dir / "IMG_0001.png",
            )

    def test_build_output_path_can_preserve_relative_source_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "day1" / "IMG_0001.CR3"
            out_dir = root / "converted"

            self.assertEqual(
                cr3_convert.build_output_path(source, out_dir, "jpg", input_root=root),
                out_dir / "day1" / "IMG_0001.jpg",
            )


class FakeRaw:
    def __init__(self):
        self.kwargs = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def postprocess(self, **kwargs):
        self.kwargs = kwargs
        return "rgb-array"


class FakeRawReader:
    def __init__(self, raw):
        self.raw = raw
        self.path = None

    def imread(self, path):
        self.path = path
        return self.raw


class FakeImage:
    def __init__(self):
        self.saved = None

    def save(self, path, **kwargs):
        self.saved = (path, kwargs)


class FakeImageFactory:
    def __init__(self, image):
        self.image = image
        self.array = None
        self.mode = None

    def fromarray(self, array, mode):
        self.array = array
        self.mode = mode
        return self.image


class ConversionTests(unittest.TestCase):
    def test_convert_one_maps_quality_options_for_jpg(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "IMG_0001.CR3"
            destination = root / "IMG_0001.jpg"
            source.write_bytes(b"raw")
            raw = FakeRaw()
            image = FakeImage()

            result = cr3_convert.convert_one(
                source,
                destination,
                output_format="jpg",
                quality=96,
                auto_bright=True,
                raw_reader=FakeRawReader(raw),
                image_factory=FakeImageFactory(image),
            )

            self.assertEqual(result, destination)
            self.assertIs(raw.kwargs["use_camera_wb"], True)
            self.assertIs(raw.kwargs["no_auto_bright"], False)
            self.assertEqual(raw.kwargs["output_bps"], 8)
            self.assertEqual(
                image.saved,
                (
                    destination,
                    {
                        "format": "JPEG",
                        "quality": 96,
                        "subsampling": 0,
                        "optimize": True,
                        "progressive": True,
                    },
                ),
            )

    def test_convert_one_maps_png_options(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "IMG_0001.CR3"
            destination = root / "IMG_0001.png"
            source.write_bytes(b"raw")
            raw = FakeRaw()
            image = FakeImage()

            cr3_convert.convert_one(
                source,
                destination,
                output_format="png",
                quality=95,
                auto_bright=True,
                raw_reader=FakeRawReader(raw),
                image_factory=FakeImageFactory(image),
            )

            self.assertEqual(image.saved, (destination, {"format": "PNG", "compress_level": 6}))

    def test_convert_one_can_disable_auto_bright(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "IMG_0001.CR3"
            destination = root / "IMG_0001.jpg"
            source.write_bytes(b"raw")
            raw = FakeRaw()
            image = FakeImage()

            cr3_convert.convert_one(
                source,
                destination,
                output_format="jpg",
                quality=95,
                auto_bright=False,
                raw_reader=FakeRawReader(raw),
                image_factory=FakeImageFactory(image),
            )

            self.assertIs(raw.kwargs["no_auto_bright"], True)


class BatchAndCliTests(unittest.TestCase):
    def test_run_batch_converts_all_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "a.cr3"
            second = root / "b.cr3"
            output_dir = root / "out"
            first.write_bytes(b"raw")
            second.write_bytes(b"raw")
            calls = []

            with redirect_stdout(StringIO()):
                exit_code = cr3_convert.run_batch(
                    input_path=root,
                    output_dir=output_dir,
                    output_format="jpg",
                    quality=95,
                    recursive=False,
                    fail_fast=False,
                    converter=lambda source, destination, output_format, quality, auto_bright: calls.append(
                        (source, destination, output_format, quality, auto_bright)
                    ),
                )

            self.assertEqual(exit_code, 0)
            self.assertEqual(
                calls,
                [
                    (first, output_dir / "a.jpg", "jpg", 95, True),
                    (second, output_dir / "b.jpg", "jpg", 95, True),
                ],
            )

    def test_run_batch_preserves_subfolders_when_recursive_output_dir_is_used(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first_dir = root / "day1"
            second_dir = root / "day2"
            output_dir = root / "out"
            first_dir.mkdir()
            second_dir.mkdir()
            first = first_dir / "same.cr3"
            second = second_dir / "same.cr3"
            first.write_bytes(b"raw")
            second.write_bytes(b"raw")
            calls = []

            with redirect_stdout(StringIO()):
                exit_code = cr3_convert.run_batch(
                    input_path=root,
                    output_dir=output_dir,
                    output_format="jpg",
                    quality=95,
                    recursive=True,
                    fail_fast=False,
                    converter=lambda source, destination, output_format, quality, auto_bright: calls.append(
                        (source, destination, output_format, quality, auto_bright)
                    ),
                )

            self.assertEqual(exit_code, 0)
            self.assertEqual(
                calls,
                [
                    (first, output_dir / "day1" / "same.jpg", "jpg", 95, True),
                    (second, output_dir / "day2" / "same.jpg", "jpg", 95, True),
                ],
            )

    def test_run_batch_returns_failure_when_one_file_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "a.cr3"
            second = root / "b.cr3"
            first.write_bytes(b"raw")
            second.write_bytes(b"raw")

            def converter(source, destination, output_format, quality, auto_bright):
                if source.name == "a.cr3":
                    raise RuntimeError("decode failed")

            stdout = StringIO()
            stderr = StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exit_code = cr3_convert.run_batch(
                    input_path=root,
                    output_dir=None,
                    output_format="png",
                    quality=95,
                    recursive=False,
                    fail_fast=False,
                    converter=converter,
                )

            self.assertEqual(exit_code, 1)
            self.assertIn("decode failed", stderr.getvalue())
            self.assertIn("b.cr3", stdout.getvalue())

    def test_parse_args_supports_format_and_quality(self):
        args = cr3_convert.parse_args(["D:/photos", "-f", "jpg", "-q", "97", "--recursive"])

        self.assertEqual(args.input_path, Path("D:/photos"))
        self.assertEqual(args.output_format, "jpg")
        self.assertEqual(args.quality, 97)
        self.assertIs(args.recursive, True)
        self.assertIs(args.auto_bright, True)

    def test_parse_args_supports_disabling_auto_bright(self):
        args = cr3_convert.parse_args(["D:/photos", "--no-auto-bright"])

        self.assertIs(args.auto_bright, False)
