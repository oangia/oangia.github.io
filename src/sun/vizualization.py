import math
from typing import Sequence

import matplotlib.pyplot as plt
import numpy as np
import torch


def to_img(x: object, idx: int = 0) -> np.ndarray:
    """Convert a PyTorch tensor or NumPy array into a displayable HWC image."""
    if isinstance(x, torch.Tensor):
        arr = x.detach().cpu().float()
        if arr.ndim == 4:
            arr = arr[idx]
        if arr.ndim == 3 and arr.shape[0] in (1, 3):
            arr = arr.permute(1, 2, 0)
        np_arr = arr.numpy()
    else:
        np_arr = np.asarray(x)
        if np_arr.ndim == 4:
            np_arr = np_arr[idx]

    if np_arr.dtype != np.uint8:
        np_arr = np.clip(np_arr, 0.0, 1.0)
        np_arr = (np_arr * 255.0).astype(np.uint8)

    if np_arr.ndim == 3 and np_arr.shape[-1] == 1:
        np_arr = np_arr.squeeze(-1)
    return np_arr


def display_frames(
    frames: Sequence[object],
    cols: int = 8,
    sources: Sequence[tuple[str, int]] | None = None,
    figsize_scale: float = 2.0,
) -> None:
    """Plot a grid of frames, optionally labeling each tile with its source metadata."""
    n = len(frames)
    if n == 0:
        return

    cols = max(1, cols)
    rows = math.ceil(n / cols)

    fig, axes = plt.subplots(rows, cols, figsize=(cols * figsize_scale, rows * figsize_scale))
    axes_flat = np.atleast_1d(axes).flatten()

    for i, ax in enumerate(axes_flat):
        if i < n:
            arr = to_img(frames[i])
            ax.imshow(arr, cmap="gray" if arr.ndim == 2 else None)
            if sources is not None and i < len(sources):
                vid_name, vid_idx = sources[i]
                title = f"{vid_name}:{vid_idx:04d}"
            else:
                title = str(i)
            ax.set_title(title, fontsize=8)
        ax.axis("off")

    plt.tight_layout()
    plt.show()
    plt.close(fig)


def show_panel_result(
    panels: Sequence[tuple[object, str]],
    title: str = "",
    idx: int = 0,
    figsize_scale: float = 3.0,
) -> None:
    """Render side-by-side image panels (e.g., input, mask, prediction) for sample `idx`."""
    if not panels:
        return

    fig, axes = plt.subplots(1, len(panels), figsize=(figsize_scale * len(panels), figsize_scale))
    axes_list = list(np.atleast_1d(axes).flatten())

    for ax, (img, label) in zip(axes_list, panels):
        arr = to_img(img, idx=idx)
        ax.imshow(arr, cmap="gray" if arr.ndim == 2 else None)
        ax.set_title(f"{title} — {label}" if title else label, fontsize=9)
        ax.axis("off")

    plt.tight_layout()
    plt.show()
    plt.close(fig)
