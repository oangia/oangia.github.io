from dataclasses import dataclass
import torch
import torch.nn as nn
import torch.nn.functional as F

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


@dataclass(frozen=True)
class LossConfig:
    lam_bg: float = 1.0
    lam_hole: float = 1.25
    lam_seam: float = 0.75
    lam_seam_grad: float = 0.35
    lam_feat: float = 0.5
    lam_anti_avg: float = 0.75     # local contrast + gradient direction + complex FFT
    lam_freq_stage1: float = 0.2
    seam_dilate_px: int = 6
    seam_erode_px: int = 2
    feat_pad_px: int = 16
    feat_scales: tuple[float, ...] = (1.0, 0.5)


class InpaintingLoss(nn.Module):
    """Inpainting loss tuned against mean/blur collapse."""

    def __init__(self, cfg: LossConfig | None = None) -> None:
        super().__init__()
        self.cfg = cfg if cfg is not None else LossConfig()

    def freq_for_epoch(self, epoch_num: int) -> float:
        return self.cfg.lam_freq_stage1

    @staticmethod
    def _avg_pool_reflect(x: torch.Tensor, k: int) -> torch.Tensor:
        pad = k // 2
        return F.avg_pool2d(
            F.pad(x, (pad, pad, pad, pad), mode="reflect"),
            kernel_size=k,
            stride=1,
        )

    @staticmethod
    def _grad_xy(x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        dx = x[:, :, :, 1:] - x[:, :, :, :-1]
        dy = x[:, :, 1:, :] - x[:, :, :-1, :]
        return dx, dy

    def hole_loss(
        self,
        pred: torch.Tensor,
        target: torch.Tensor,
        mask: torch.Tensor,
    ) -> torch.Tensor:
        m = mask.clamp(0.0, 1.0)
        l_col = masked_mean(charbonnier(pred - target), m)

        dx_p, dy_p = self._grad_xy(pred)
        dx_t, dy_t = self._grad_xy(target)
        m_x = torch.minimum(m[:, :, :, 1:], m[:, :, :, :-1])
        m_y = torch.minimum(m[:, :, 1:, :], m[:, :, :-1, :])

        l_dx = masked_mean(charbonnier(dx_p - dx_t), m_x)
        l_dy = masked_mean(charbonnier(dy_p - dy_t), m_y)
        return l_col + 0.5 * (l_dx + l_dy)

    def feature_loss(
        self,
        pred: torch.Tensor,
        target: torch.Tensor,
        mask: torch.Tensor,
    ) -> torch.Tensor:
        p_crop, t_crop, _ = crop_around_mask(
            pred, target, mask, pad_px=self.cfg.feat_pad_px
        )
        total = pred.new_zeros(())
        scales = self.cfg.feat_scales
        for scale in scales:
            if scale < 1.0:
                nh = max(8, int(round(p_crop.shape[-2] * scale)))
                nw = max(8, int(round(p_crop.shape[-1] * scale)))
                p_s = F.interpolate(
                    p_crop, size=(nh, nw), mode="bilinear", align_corners=False
                )
                t_s = F.interpolate(
                    t_crop, size=(nh, nw), mode="bilinear", align_corners=False
                )
            else:
                p_s, t_s = p_crop, t_crop

            l_col = charbonnier(p_s - t_s).mean()
            dx_p, dy_p = self._grad_xy(p_s)
            dx_t, dy_t = self._grad_xy(t_s)
            l_grad = 0.5 * (
                charbonnier(dx_p - dx_t).mean() + charbonnier(dy_p - dy_t).mean()
            )
            total = total + (l_col + l_grad) / len(scales)
        return total

    def anti_average_loss(
        self,
        pred: torch.Tensor,
        target: torch.Tensor,
        mask: torch.Tensor,
        region: torch.Tensor,
    ) -> torch.Tensor:
        # 1. Local contrast / variance ratio (prevents flattening inside the hole)
        contrast_loss = pred.new_zeros(())
        for k in (5, 11):
            mu_p = self._avg_pool_reflect(pred, k)
            mu_t = self._avg_pool_reflect(target, k)
            var_p = (self._avg_pool_reflect(pred.square(), k) - mu_p.square()).clamp_min(1e-6)
            var_t = (self._avg_pool_reflect(target.square(), k) - mu_t.square()).clamp_min(1e-6)
            std_p = torch.sqrt(var_p)
            std_t = torch.sqrt(var_t)
            # Penalize both under-dispersed (blurry) and over-dispersed patches
            ratio_err = torch.abs(torch.log((std_p + 1e-3) / (std_t + 1e-3)))
            contrast_loss = contrast_loss + masked_mean(ratio_err, region)
        contrast_loss = contrast_loss / 2.0

        # 2. Gradient direction alignment on active target edges (stops ramp/smear)
        p_pad = F.pad(pred, (1, 1, 1, 1), mode="reflect")
        t_pad = F.pad(target, (1, 1, 1, 1), mode="reflect")
        gx_p, gy_p = p_pad[:, :, 1:-1, 2:] - p_pad[:, :, 1:-1, :-2], p_pad[:, :, 2:, 1:-1] - p_pad[:, :, :-2, 1:-1]
        gx_t, gy_t = t_pad[:, :, 1:-1, 2:] - t_pad[:, :, 1:-1, :-2], t_pad[:, :, 2:, 1:-1] - t_pad[:, :, :-2, 1:-1]

        mag_t = torch.sqrt(gx_t.square() + gy_t.square() + 1e-8)
        active = (mag_t > 0.03).to(pred.dtype) * region
        dot = gx_p * gx_t + gy_p * gy_t
        denom = torch.sqrt(gx_p.square() + gy_p.square() + 1e-6) * mag_t
        cos_sim = (dot / denom).clamp(-1.0, 1.0)
        dir_loss = masked_mean(1.0 - cos_sim, active)

        # 3. Phase-preserving cropped FFT (keeps spatial alignment, not just energy)
        p_crop, t_crop, _ = crop_around_mask(pred, target, mask, pad_px=self.cfg.feat_pad_px)
        fft_p = torch.fft.rfft2(p_crop, norm="ortho")
        fft_t = torch.fft.rfft2(t_crop, norm="ortho")
        phase_err = torch.abs(fft_p - fft_t) / (torch.abs(fft_t) + 0.1)
        fft_phase_loss = phase_err.mean()

        return contrast_loss + 0.5 * dir_loss + 0.25 * fft_phase_loss

    def freq_loss(
        self,
        pred: torch.Tensor,
        target: torch.Tensor,
        region: torch.Tensor,
    ) -> torch.Tensor:
        p_reg = pred * region + target * (1.0 - region)
        fft_p = torch.fft.fft2(p_reg, norm="ortho")
        fft_t = torch.fft.fft2(target, norm="ortho")
        return F.l1_loss(
            torch.log1p(torch.abs(fft_p)),
            torch.log1p(torch.abs(fft_t)),
        )

    def forward(
        self,
        pred: torch.Tensor,
        target: torch.Tensor,
        mask: torch.Tensor,
        lam_freq: float | None = None,
        metrics: dict[str, float] | None = None,
    ) -> torch.Tensor:
        cfg = self.cfg
        mask_c = mask.clamp(0.0, 1.0)
        bg_mask = (1.0 - mask_c).clamp(0.0, 1.0)
        ring_mask = build_seam_ring(
            mask_c, dilate_px=cfg.seam_dilate_px, erode_px=cfg.seam_erode_px
        )
        region = torch.maximum(mask_c, ring_mask).clamp(0.0, 1.0)
        diff = pred - target

        l_bg = masked_mean(charbonnier(diff), bg_mask)
        l_hole = self.hole_loss(pred, target, mask_c)

        l_seam_px = masked_mean(charbonnier(diff), ring_mask)
        l_seam_grad = seam_gradient_loss(pred, target, ring_mask)
        l_seam = l_seam_px + cfg.lam_seam_grad * l_seam_grad

        l_feat = self.feature_loss(pred, target, mask_c)
        l_anti_avg = self.anti_average_loss(pred, target, mask_c, region)
        l_freq = self.freq_loss(pred, target, region)

        effective_lam_freq = cfg.lam_freq_stage1 if lam_freq is None else lam_freq
        total = (
            cfg.lam_bg * l_bg
            + cfg.lam_hole * l_hole
            + cfg.lam_seam * l_seam
            + cfg.lam_feat * l_feat
            + cfg.lam_anti_avg * l_anti_avg
            + effective_lam_freq * l_freq
        )

        if metrics is not None:
            metrics["bg"] = float(l_bg.detach().item())
            metrics["hole"] = float(l_hole.detach().item())
            metrics["seam"] = float(l_seam.detach().item())
            metrics["feat"] = float(l_feat.detach().item())
            metrics["anti_avg"] = float(l_anti_avg.detach().item())
            metrics["freq"] = float(l_freq.detach().item())
        return total
