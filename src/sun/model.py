import torch
import torch.nn as nn
from .dit_models import DiT

class DiTInpaintBackbone(nn.Module):
    def __init__(
        self,
        input_size: int = 16,
        patch_size: int = 2,
        hidden_size: int = 768,
        depth: int = 12,
        num_heads: int = 12,
        latent_ch: int = 4,
        num_classes: int = 1000,
        learn_sigma: bool = False,
    ):
        super().__init__()
        self.latent_ch = latent_ch
        in_ch = latent_ch * 2 + 1

        self.dit = DiT(
            input_size=input_size,
            patch_size=patch_size,
            in_channels=latent_ch,
            hidden_size=hidden_size,
            depth=depth,
            num_heads=num_heads,
            num_classes=num_classes,
            learn_sigma=learn_sigma,
        )

        old = self.dit.x_embedder.proj
        new = nn.Conv2d(
            in_ch,
            old.out_channels,
            kernel_size=old.kernel_size,
            stride=old.stride,
            bias=old.bias is not None,
        )
        with torch.no_grad():
            new.weight.zero_()
            new.weight[:, :latent_ch] = old.weight
            if old.bias is not None:
                new.bias.copy_(old.bias)

        self.dit.x_embedder.proj = new
        self.dit.in_channels = in_ch

    def forward(
        self,
        z_t: torch.Tensor,
        masked_lat: torch.Tensor,
        mask_lat: torch.Tensor,
        t: torch.Tensor,
        y: torch.Tensor,
    ) -> torch.Tensor:
        x_in = torch.cat([z_t, masked_lat, mask_lat], dim=1)
        out = self.dit(x_in, t, y)
        return out[0] if isinstance(out, (tuple, list)) else out
