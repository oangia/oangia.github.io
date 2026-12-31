from pathlib import Path
import cv2
import numpy as np

VIDEO_EXTS = (".mp4", ".avi", ".mov", ".mkv", ".webm", ".m4v")

class VideoProcessing:
    def __init__(self, exts: tuple[str, ...] = VIDEO_EXTS) -> None:
        self.exts = tuple(exts)

    def find_video_files(
        self,
        video_dir: Path | str,
        exts: tuple[str, ...] | None = None,
    ) -> list[Path]:
        video_dir = Path(video_dir)
        if not video_dir.exists():
            raise FileNotFoundError(f"Video directory not found: {video_dir.resolve()}")
        if not video_dir.is_dir():
            raise NotADirectoryError(f"Expected a directory: {video_dir.resolve()}")

        ext_set = {e.lower() for e in (self.exts if exts is None else exts)}
        return [
            p
            for p in sorted(video_dir.rglob("*"))
            if p.is_file() and p.suffix.lower() in ext_set
        ]

    def video_to_frames(
        self,
        path: Path | str,
        fps: float | None = None,
        limit: int | None = None,
    ) -> list[np.ndarray]:
        video_path = Path(path)
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path.resolve()}")

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise IOError(f"Failed to open video: {video_path.resolve()}")

        src_fps = cap.get(cv2.CAP_PROP_FPS)
        step = (
            max(1, round(src_fps / fps))
            if (fps is not None and fps > 0 and src_fps and src_fps > 0)
            else 1
        )

        frames: list[np.ndarray] = []
        try:
            idx = 0
            while True:
                ok, bgr = cap.read()
                if not ok or bgr is None:
                    break
                if idx % step == 0:
                    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                    frames.append(rgb)
                    if limit is not None and len(frames) >= limit:
                        break
                idx += 1
        finally:
            cap.release()

        if not frames:
            raise RuntimeError(f"No frames read from video: {video_path.resolve()}")
        return frames

    def frames_from_videos_dir(
        self,
        video_dir: Path | str,
        fps: float | None = None,
        limit: int | None = None,
        exts: tuple[str, ...] | None = None,
    ) -> tuple[list[np.ndarray], list[tuple[str, int]]]:
        active_exts = self.exts if exts is None else exts
        video_files = self.find_video_files(video_dir, exts=active_exts)
        if not video_files:
            raise RuntimeError(
                f"No video files {active_exts} found in: {Path(video_dir).resolve()}"
            )

        all_frames: list[np.ndarray] = []
        sources: list[tuple[str, int]] = []

        for vid_path in video_files:
            remaining = None if limit is None else max(0, limit - len(all_frames))
            if remaining == 0:
                break
            try:
                vid_frames = self.video_to_frames(vid_path, fps=fps, limit=remaining)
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
