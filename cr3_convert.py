import argparse
import sys
from pathlib import Path


def collect_inputs(input_path: Path, recursive: bool) -> list[Path]:
    path = Path(input_path)
    if path.is_file():
        if path.suffix.lower() != ".cr3":
            raise ValueError(f"Input file is not a CR3 file: {path}")
        return [path]
    if not path.is_dir():
        raise FileNotFoundError(f"Input path does not exist: {path}")

    pattern = "**/*" if recursive else "*"
    return sorted(
        candidate
        for candidate in path.glob(pattern)
        if candidate.is_file() and candidate.suffix.lower() == ".cr3"
    )


def build_output_path(
    source: Path,
    output_dir: Path | None,
    output_format: str,
    input_root: Path | None = None,
) -> Path:
    destination_dir = Path(output_dir) if output_dir is not None else Path(source).parent
    if output_dir is not None and input_root is not None:
        try:
            relative_parent = Path(source).parent.relative_to(input_root)
        except ValueError:
            relative_parent = Path()
        destination_dir = destination_dir / relative_parent
    return destination_dir / f"{Path(source).stem}.{output_format.lower()}"


def convert_one(
    source: Path,
    destination: Path,
    output_format: str,
    quality: int,
    auto_bright: bool = True,
    raw_reader=None,
    image_factory=None,
) -> Path:
    raw_reader = raw_reader or _load_rawpy()
    image_factory = image_factory or _load_image_module()
    destination.parent.mkdir(parents=True, exist_ok=True)

    with raw_reader.imread(str(source)) as raw:
        rgb = raw.postprocess(
            use_camera_wb=True,
            no_auto_bright=not auto_bright,
            output_bps=8,
        )

    image = image_factory.fromarray(rgb, "RGB")
    normalized_format = output_format.lower()
    if normalized_format in {"jpg", "jpeg"}:
        image.save(
            destination,
            format="JPEG",
            quality=quality,
            subsampling=0,
            optimize=True,
            progressive=True,
        )
    elif normalized_format == "png":
        image.save(destination, format="PNG", compress_level=6)
    else:
        raise ValueError(f"Unsupported output format: {output_format}")
    return destination


def _load_rawpy():
    import rawpy

    return rawpy


def _load_image_module():
    from PIL import Image

    return Image


def run_batch(
    input_path: Path,
    output_dir: Path | None,
    output_format: str,
    quality: int,
    recursive: bool,
    fail_fast: bool,
    auto_bright: bool = True,
    converter=convert_one,
) -> int:
    sources = collect_inputs(input_path, recursive)
    if not sources:
        print(f"No CR3 files found in {input_path}", file=sys.stderr)
        return 1

    failures = 0
    for source in sources:
        input_root = input_path if recursive and Path(input_path).is_dir() else None
        destination = build_output_path(source, output_dir, output_format, input_root=input_root)
        try:
            converter(source, destination, output_format, quality, auto_bright)
            print(f"Converted {source} -> {destination}")
        except Exception as exc:
            failures += 1
            print(f"Failed {source}: {exc}", file=sys.stderr)
            if fail_fast:
                break

    return 1 if failures else 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="cr3-convert",
        description="Convert Canon CR3 RAW files to high-quality JPG or PNG images.",
    )
    parser.add_argument("input_path", type=Path, help="CR3 file or directory to convert")
    parser.add_argument("-o", "--output-dir", type=Path, help="Directory for converted images")
    parser.add_argument(
        "-f",
        "--format",
        dest="output_format",
        choices=("jpg", "png"),
        default="jpg",
        help="Output format. JPG is default because file size stays closer to CR3.",
    )
    parser.add_argument(
        "-q",
        "--quality",
        type=int,
        default=95,
        help="JPG quality from 1 to 100. Ignored for PNG.",
    )
    parser.add_argument("--recursive", action="store_true", help="Convert CR3 files recursively")
    parser.add_argument("--fail-fast", action="store_true", help="Stop after the first failure")
    parser.add_argument(
        "--no-auto-bright",
        action="store_false",
        dest="auto_bright",
        help="Disable rawpy auto brightness. Output may look darker but is closer to a neutral RAW render.",
    )
    parser.set_defaults(auto_bright=True)
    args = parser.parse_args(argv)
    if not 1 <= args.quality <= 100:
        parser.error("--quality must be between 1 and 100")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    return run_batch(
        input_path=args.input_path,
        output_dir=args.output_dir,
        output_format=args.output_format,
        quality=args.quality,
        recursive=args.recursive,
        fail_fast=args.fail_fast,
        auto_bright=args.auto_bright,
    )


if __name__ == "__main__":
    raise SystemExit(main())
