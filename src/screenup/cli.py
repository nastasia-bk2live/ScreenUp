from __future__ import annotations

import argparse
import json
from pathlib import Path

from .extractor import ExtractConfig, extract_slides


def parse_roi(value: str) -> tuple[float, float, float, float]:
    parts = [p.strip() for p in value.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("ROI must be x1,y1,x2,y2")
    try:
        x1, y1, x2, y2 = map(float, parts)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("ROI values must be numeric") from exc

    if not (0.0 <= x1 < x2 <= 1.0 and 0.0 <= y1 < y2 <= 1.0):
        raise argparse.ArgumentTypeError("ROI values must satisfy 0<=x1<x2<=1 and 0<=y1<y2<=1")
    return x1, y1, x2, y2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="screenup",
        description="Extract lecture slides from local video files.",
    )

    parser.add_argument("--input", required=True, help="Path to local video file (mp4/mkv/mov).")
    parser.add_argument("--out", required=True, help="Output directory.")
    parser.add_argument("--format", choices=["jpg", "png"], default="jpg", help="Slide image format.")
    parser.add_argument("--sample-fps", type=float, default=2.0, help="How many frames per second to sample.")
    parser.add_argument("--diff-threshold", type=float, default=0.18, help="Threshold for slide change detection.")
    parser.add_argument("--min-interval", type=float, default=1.5, help="Minimum seconds between two slides.")
    parser.add_argument(
        "--roi",
        type=parse_roi,
        default=(0.1, 0.1, 0.9, 0.9),
        help="Normalized ROI as x1,y1,x2,y2 (0..1).",
    )
    parser.add_argument("--max-width", type=int, default=640, help="Resize ROI width before comparison.")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    input_path = Path(args.input)
    out_dir = Path(args.out)

    cfg = ExtractConfig(
        sample_fps=args.sample_fps,
        diff_threshold=args.diff_threshold,
        min_interval_sec=args.min_interval,
        roi=args.roi,
        max_width=args.max_width,
        image_format=args.format,
    )

    result = extract_slides(input_path, out_dir, cfg)
    print(f"Done. Saved {len(result['slides'])} slides to: {result['slides_dir']}")
    print(f"JSON: {result['json_path']}")
    print(f"CSV : {result['csv_path']}")
    print(json.dumps({"slides": len(result["slides"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
