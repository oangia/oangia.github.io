import matplotlib.pyplot as plt
import numpy as np
import torch

def _to_img(x, idx: int = 0) -> np.ndarray:
    if isinstance(x, torch.Tensor):
        arr = x.detach().cpu().float()
        if arr.ndim == 4:
            arr = arr[idx]
        if arr.ndim == 3 and arr.shape[0] in (1, 3):
            arr = arr.permute(1, 2, 0)
        arr = arr.numpy()
    else:
        arr = np.asarray(x)
        if arr.ndim == 4:
            arr = arr[idx]

    if arr.dtype != np.uint8:
        arr = np.clip(arr, 0.0, 1.0)
        arr = (arr * 255.0).astype(np.uint8)
    return arr.squeeze(-1) if (arr.ndim == 3 and arr.shape[-1] == 1) else arr

def show_panel_result(panels: list[tuple[object, str]], title: str = "", idx: int = 0) -> None:
    fig, axes = plt.subplots(1, len(panels), figsize=(3 * len(panels), 3))
    if len(panels) == 1:
        axes = [axes]

    for ax, (img, label) in zip(axes, panels):
        arr = _to_img(img, idx=idx)
        ax.imshow(arr, cmap="gray" if arr.ndim == 2 else None)
        ax.set_title(f"{title} — {label}" if title else label, fontsize=9)
        ax.axis("off")

    plt.tight_layout()
    plt.show()
    plt.close(fig)
