from pathlib import Path
import cv2
import numpy as np
import torch
import torch.nn.functional as F


def charbonnier(diff: torch.Tensor, eps: float = 1e-3) -> torch.Tensor:
    return torch.sqrt(diff * diff + eps * eps) - eps


def masked_mean(
    x: torch.Tensor,
    mask: torch.Tensor,
    eps: float = 1e-6,
) -> torch.Tensor:
    weights = mask.expand_as(x)
    return (x * weights).sum() / (weights.sum() + eps)


def build_seam_ring(
    mask: torch.Tensor,
    dilate_px: int = 6,
    erode_px: int = 2,
) -> torch.Tensor:
    m = (mask > 0.5).float()
    dilated = F.max_pool2d(
        m,
        kernel_size=2 * dilate_px + 1,
        stride=1,
        padding=dilate_px,
    )
    if erode_px > 0:
        eroded = 1.0 - F.max_pool2d(
            1.0 - m,
            kernel_size=2 * erode_px + 1,
            stride=1,
            padding=erode_px,
        )
    else:
        eroded = m
    return (dilated - eroded).clamp(0.0, 1.0)


def crop_around_mask(
    pred: torch.Tensor,
    target: torch.Tensor,
    mask: torch.Tensor,
    pad_px: int = 16,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    _, _, h, w = pred.shape
    m2d = (mask[:, 0] > 0.5).any(dim=0)
    ys, xs = torch.where(m2d)
    if len(xs) == 0:
        return pred, target, mask

    y0 = max(0, int(ys.min().item()) - pad_px)
    y1 = min(h, int(ys.max().item()) + 1 + pad_px)
    x0 = max(0, int(xs.min().item()) - pad_px)
    x1 = min(w, int(xs.max().item()) + 1 + pad_px)
    return (
        pred[:, :, y0:y1, x0:x1],
        target[:, :, y0:y1, x0:x1],
        mask[:, :, y0:y1, x0:x1],
    )


def seam_gradient_loss(
    pred: torch.Tensor,
    target: torch.Tensor,
    ring_mask: torch.Tensor,
    eps: float = 1e-3,
) -> torch.Tensor:
    dx_p = pred[:, :, :, 1:] - pred[:, :, :, :-1]
    dy_p = pred[:, :, 1:, :] - pred[:, :, :-1, :]
    dx_t = target[:, :, :, 1:] - target[:, :, :, :-1]
    dy_t = target[:, :, 1:, :] - target[:, :, :-1, :]

    ring_x = torch.minimum(ring_mask[:, :, :, 1:], ring_mask[:, :, :, :-1])
    ring_y = torch.minimum(ring_mask[:, :, 1:, :], ring_mask[:, :, :-1, :])

    return 0.5 * (
        masked_mean(charbonnier(dx_p - dx_t, eps=eps), ring_x)
        + masked_mean(charbonnier(dy_p - dy_t, eps=eps), ring_y)
    )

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
