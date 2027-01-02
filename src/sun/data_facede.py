from .image import ImageProcessor
from .video import VideoProcessor
from pathlib import Path

class DataFacede:
    IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}

    @classmethod
    def from_image(cls, img_path: str | Path):
        return [ImageProcessor(img_path).to_frame()]

    @classmethod
    def from_video(cls, video_path: str | Path, fps=None, frame_limit=None):
        return VideoProcessor.video_to_frames(
            video_path,
            fps=fps, limit=frame_limit,
        )

    @classmethod
    def from_dir(
        cls,
        dir_path: str | Path,
        fps=None,
        frame_limit_per_video=None,
        max_frames=None,
        recursive: bool = False,
    ):
        root = Path(dir_path)
        files = sorted(root.rglob("*") if recursive else root.iterdir())

        frames = []
        for path in files:
            if not path.is_file():
                continue
            ext = path.suffix.lower()
            if ext in cls.IMAGE_EXTS:
                frames.extend(cls.from_image(path))
            elif ext in cls.VIDEO_EXTS:
                frames.extend(
                    cls.from_video(
                        path,
                        fps=fps,
                        frame_limit=frame_limit_per_video,
                    )
                )
            if max_frames is not None and len(frames) >= max_frames:
                return frames[:max_frames]
        return frames
