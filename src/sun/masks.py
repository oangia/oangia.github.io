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
