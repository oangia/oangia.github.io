from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn

from .checkpoint import Checkpoint

class EpochHelper:
    """Reusable epoch, minimal-step, dual-checkpoint, and preview helper."""

    def __init__(
        self,
        model: nn.Module,
        optimizer: torch.optim.Optimizer,
        device: torch.device,
        *,
        every_n_epochs: int = 10,
        max_steps_per_epoch: int | None = 1,
        latest_ckpt_path: Path | str | None = None,
        periodic_ckpt_path: Path | str | None = None,
        checkpoint: Checkpoint | None = None,
        preview_fn: Callable[[nn.Module, int, float, Any], None] | None = None,
        grad_clip: float | None = None,
    ) -> None:
        self.model = model
        self.optimizer = optimizer
        self.device = device
        self.every_n_epochs = max(1, every_n_epochs)
        self.max_steps_per_epoch = max_steps_per_epoch
        self.preview_fn = preview_fn
        self.grad_clip = grad_clip
        self.checkpoint = checkpoint or Checkpoint(
            model=model,
            optimizer=optimizer,
            device=device,
            latest_path=latest_ckpt_path,
            periodic_path=periodic_ckpt_path,
        )

    def load_if_exists(self, path: Path | str | None = None) -> bool:
        return self.checkpoint.load(path) is not None

    def run_epoch(
        self,
        epoch: int,
        batches: Iterable[Any],
        step_fn: Callable[[nn.Module, Any], torch.Tensor],
        *,
        preview_payload: Any = None,
        extra_ckpt: dict[str, Any] | None = None,
    ) -> float:
        self.model.train()
        losses: list[float] = []

        for step, batch in enumerate(batches, start=1):
            self.optimizer.zero_grad(set_to_none=True)
            loss = step_fn(self.model, batch)
            loss.backward()
            if self.grad_clip is not None:
                nn.utils.clip_grad_norm_(self.model.parameters(), self.grad_clip)
            self.optimizer.step()
            losses.append(float(loss.item()))

            if self.max_steps_per_epoch is not None and step >= self.max_steps_per_epoch:
                break

        mean_loss = sum(losses) / max(1, len(losses))
        self.checkpoint.save_latest(loss=mean_loss, extra=extra_ckpt)

        if epoch % self.every_n_epochs == 0:
            self.checkpoint.save_periodic(loss=mean_loss, extra=extra_ckpt)
            if self.preview_fn is not None:
                was_training = self.model.training
                self.model.eval()
                with torch.no_grad():
                    self.preview_fn(self.model, epoch, mean_loss, preview_payload)
                if was_training:
                    self.model.train()

        return mean_loss
