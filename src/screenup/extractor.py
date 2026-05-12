from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import csv
import json

import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim


@dataclass
class ExtractConfig:
    sample_fps: float = 2.0
    diff_threshold: float = 0.18
    min_interval_sec: float = 1.5
    roi: tuple[float, float, float, float] = (0.1, 0.1, 0.9, 0.9)
    max_width: int = 640
    image_format: str = "jpg"


def _timestamp_hhmmss(seconds: float) -> str:
    ms_total = int(round(seconds * 1000))
    h = ms_total // 3_600_000
    m = (ms_total % 3_600_000) // 60_000
    s = (ms_total % 60_000) // 1000
    ms = ms_total % 1000
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"


def _crop_roi(frame: np.ndarray, roi: tuple[float, float, float, float]) -> np.ndarray:
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = roi
    left = int(x1 * w)
    top = int(y1 * h)
    right = int(x2 * w)
    bottom = int(y2 * h)
    return frame[top:bottom, left:right]


def _preprocess(frame: np.ndarray, max_width: int) -> np.ndarray:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    if w > max_width:
        new_h = int(h * (max_width / w))
        gray = cv2.resize(gray, (max_width, new_h), interpolation=cv2.INTER_AREA)
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    return gray


def _frame_diff_score(prev_proc: np.ndarray, curr_proc: np.ndarray) -> float:
    sim = ssim(prev_proc, curr_proc, data_range=255)
    return 1.0 - float(sim)


def extract_slides(video_path: Path, out_dir: Path, cfg: ExtractConfig) -> dict:
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    if video_path.suffix.lower() not in {".mp4", ".mkv", ".mov"}:
        raise ValueError("Only mp4/mkv/mov are supported")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    native_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    duration_sec = frame_count / native_fps if frame_count > 0 else 0.0
    step_frames = max(1, int(round(native_fps / cfg.sample_fps)))

    slides_dir = out_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)

    slides: list[dict] = []

    ok, first_frame = cap.read()
    if not ok:
        cap.release()
        raise RuntimeError("Video has no readable frames")

    first_sec = 0.0
    first_name = f"slide_{1:04d}.{cfg.image_format}"
    first_path = slides_dir / first_name
    cv2.imwrite(str(first_path), first_frame)
    slides.append(
        {
            "index": 1,
            "timestamp_sec": first_sec,
            "timestamp_hhmmss": _timestamp_hhmmss(first_sec),
            "image_file": str(Path("slides") / first_name),
        }
    )

    prev_accept_roi = _crop_roi(first_frame, cfg.roi)
    prev_accept_proc = _preprocess(prev_accept_roi, cfg.max_width)
    last_accept_sec = 0.0
    slide_idx = 1

    current_frame_idx = 0
    while True:
        current_frame_idx += step_frames
        cap.set(cv2.CAP_PROP_POS_FRAMES, current_frame_idx)
        ok, frame = cap.read()
        if not ok:
            break

        curr_sec = current_frame_idx / native_fps
        if curr_sec - last_accept_sec < cfg.min_interval_sec:
            continue

        curr_roi = _crop_roi(frame, cfg.roi)
        curr_proc = _preprocess(curr_roi, cfg.max_width)
        score = _frame_diff_score(prev_accept_proc, curr_proc)

        if score >= cfg.diff_threshold:
            slide_idx += 1
            img_name = f"slide_{slide_idx:04d}.{cfg.image_format}"
            img_path = slides_dir / img_name
            cv2.imwrite(str(img_path), frame)

            slides.append(
                {
                    "index": slide_idx,
                    "timestamp_sec": round(curr_sec, 3),
                    "timestamp_hhmmss": _timestamp_hhmmss(curr_sec),
                    "image_file": str(Path("slides") / img_name),
                }
            )
            prev_accept_proc = curr_proc
            last_accept_sec = curr_sec

    cap.release()

    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "slides.json"
    csv_path = out_dir / "slides.csv"

    payload = {
        "video_file": str(video_path),
        "duration_sec": round(duration_sec, 3),
        "sample_fps": cfg.sample_fps,
        "diff_threshold": cfg.diff_threshold,
        "min_interval_sec": cfg.min_interval_sec,
        "roi": cfg.roi,
        "slides": slides,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["index", "timestamp_sec", "timestamp_hhmmss", "image_file"],
        )
        writer.writeheader()
        writer.writerows(slides)

    return {
        "slides": slides,
        "slides_dir": str(slides_dir),
        "json_path": str(json_path),
        "csv_path": str(csv_path),
    }
