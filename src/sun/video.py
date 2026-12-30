from pathlib import Path
import cv2
import numpy as np

VIDEO_EXTS = (".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v")


def find_video_files(
    video_dir: Path,
    exts: tuple[str, ...] = VIDEO_EXTS,
) -> list[Path]:
    video_dir = Path(video_dir)
    if not video_dir.exists():
        raise FileNotFoundError(f"Video directory not found: {video_dir.resolve()}")
    if not video_dir.is_dir():
        raise NotADirectoryError(f"Expected a directory: {video_dir.resolve()}")

    ext_set = {e.lower() for e in exts}
    return [
        p
        for p in sorted(video_dir.rglob("*"))
        if p.is_file() and p.suffix.lower() in ext_set
    ]


def load_video_frames(
    video_path: Path,
    size: int = 128,
    interpolation: int = cv2.INTER_AREA,
) -> list[np.ndarray]:
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path.resolve()}")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise IOError(f"Failed to open video: {video_path.resolve()}")

    frames: list[np.ndarray] = []
    try:
        while True:
            ok, bgr = cap.read()
            if not ok or bgr is None:
                break
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            frames.append(cv2.resize(rgb, (size, size), interpolation=interpolation))
    finally:
        cap.release()

    if not frames:
        raise RuntimeError(f"No frames read from video: {video_path.resolve()}")
    return frames


def load_videos_from_dir(
    video_dir: Path,
    size: int = 128,
    exts: tuple[str, ...] = VIDEO_EXTS,
    interpolation: int = cv2.INTER_AREA,
) -> tuple[list[np.ndarray], list[tuple[str, int]]]:
    video_files = find_video_files(video_dir, exts=exts)
    if not video_files:
        raise RuntimeError(f"No video files {exts} found in: {Path(video_dir).resolve()}")

    all_frames: list[np.ndarray] = []
    sources: list[tuple[str, int]] = []

    for vid_path in video_files:
        try:
            vid_frames = load_video_frames(
                vid_path,
                size=size,
                interpolation=interpolation,
            )
        except Exception as exc:
            print(f"[warn] skipping {vid_path.name}: {exc}")
            continue

        for idx, frame in enumerate(vid_frames):
            all_frames.append(frame)
            sources.append((vid_path.name, idx))
        print(f"[video] {vid_path.name}: {len(vid_frames)} frames")

    if not all_frames:
        raise RuntimeError(
            f"Failed to read any frames from videos in: {Path(video_dir).resolve()}"
        )

    return all_frames, sources
