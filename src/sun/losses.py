import torch
import torch.nn as nn
import torch.nn.functional as F
from .masks import build_seam_ring, charbonnier, masked_mean, crop_around_mask, seam_gradient_loss
from dataclasses import dataclass

@dataclass(frozen=True)
class LossConfig:
    lam_bg: float = 1.0
    lam_seam: float = 3.0
    lam_seam_grad: float = 0.5
    lam_feat: float = 0.25
    lam_freq_stage1: float = 0.05
    lam_freq_stage2: float = 0.35
    seam_dilate_px: int = 6
    seam_erode_px: int = 2
    feat_pad_px: int = 16
    feat_scales: tuple[float, ...] = (1.0, 0.5)
    stage1_epochs: int = 300


class InpaintingLoss(nn.Module):
    """Standalone 4-contract inpainting loss (bg, seam, feat, freq)."""

    def __init__(self, cfg: LossConfig | None = None) -> None:
        super().__init__()
        self.cfg = cfg if cfg is not None else LossConfig()

    def freq_for_epoch(self, epoch_num: int) -> float:
        if epoch_num <= self.cfg.stage1_epochs:
            return self.cfg.lam_freq_stage1
        return self.cfg.lam_freq_stage2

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
            dx_p = p_s[:, :, :, 1:] - p_s[:, :, :, :-1]
            dy_p = p_s[:, :, 1:, :] - p_s[:, :, :-1, :]
            dx_t = t_s[:, :, :, 1:] - t_s[:, :, :, :-1]
            dy_t = t_s[:, :, 1:, :] - t_s[:, :, :-1, :]
            l_grad = 0.5 * (
                charbonnier(dx_p - dx_t).mean() + charbonnier(dy_p - dy_t).mean()
            )
            total = total + (l_col + l_grad) / len(scales)
        return total

    def freq_loss(
        self,
        pred: torch.Tensor,
        target: torch.Tensor,
        mask: torch.Tensor,
    ) -> torch.Tensor:
        ring = build_seam_ring(
            mask,
            dilate_px=self.cfg.seam_dilate_px,
            erode_px=self.cfg.seam_erode_px,
        )
        region = torch.maximum(mask, ring).clamp(0.0, 1.0)
        p_reg = pred * region + target * (1.0 - region)

        fft_p = torch.fft.fft2(p_reg, norm="ortho")
        fft_t = torch.fft.fft2(target, norm="ortho")
        mag_p = torch.log1p(torch.abs(fft_p))
        mag_t = torch.log1p(torch.abs(fft_t))
        return F.l1_loss(mag_p, mag_t)

    def forward(
        self,
        pred: torch.Tensor,
        target: torch.Tensor,
        mask: torch.Tensor,
        lam_freq: float | None = None,
        metrics: dict[str, float] | None = None,
    ) -> torch.Tensor:
        cfg = self.cfg
        bg_mask = (1.0 - mask).clamp(0.0, 1.0)
        ring_mask = build_seam_ring(
            mask, dilate_px=cfg.seam_dilate_px, erode_px=cfg.seam_erode_px
        )
        diff = pred - target

        # 1. Background anchor
        l_bg = masked_mean(charbonnier(diff), bg_mask)

        # 2. Seam ring pixel + gradient continuity
        l_seam_px = masked_mean(charbonnier(diff), ring_mask)
        l_seam_grad = seam_gradient_loss(pred, target, ring_mask)
        l_seam = l_seam_px + cfg.lam_seam_grad * l_seam_grad

        # 3. Feature / structural loss on padded crop
        l_feat = self.feature_loss(pred, target, mask)

        # 4. High-frequency / texture loss
        l_freq = self.freq_loss(pred, target, mask)

        effective_lam_freq = cfg.lam_freq_stage1 if lam_freq is None else lam_freq
        total = (
            cfg.lam_bg * l_bg
            + cfg.lam_seam * l_seam
            + cfg.lam_feat * l_feat
            + effective_lam_freq * l_freq
        )

        if metrics is not None:
            metrics["bg"] = float(l_bg.detach().item())
            metrics["seam"] = float(l_seam.detach().item())
            metrics["feat"] = float(l_feat.detach().item())
            metrics["freq"] = float(l_freq.detach().item())
        return total
