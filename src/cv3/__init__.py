import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from collections.abc import Callable, Iterable
import os
from pathlib import Path
import shutil
from typing import Any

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
        preview_fn: Callable[[nn.Module, int, float, Any], None] | None = None,
        grad_clip: float | None = None,
    ) -> None:
        self.model = model
        self.optimizer = optimizer
        self.device = device
        self.every_n_epochs = max(1, every_n_epochs)
        self.max_steps_per_epoch = max_steps_per_epoch
        self.latest_ckpt_path = Path(latest_ckpt_path) if latest_ckpt_path is not None else None
        self.periodic_ckpt_path = Path(periodic_ckpt_path) if periodic_ckpt_path is not None else None
        self.preview_fn = preview_fn
        self.grad_clip = grad_clip

    def load_if_exists(self, path: Path | str | None = None) -> bool:
        target = Path(path) if path is not None else self.latest_ckpt_path
        if target is None or not target.exists():
            print(f"[ckpt] none found at {target.resolve() if target else None} (fresh)")
            return False

        try:
            ckpt = torch.load(target, map_location=self.device)
        except Exception as exc:
            print(f"[ckpt] CORRUPT at {target.resolve()}: {exc} (starting fresh)")
            return False

        if isinstance(ckpt, dict) and "model_state_dict" in ckpt:
            self.model.load_state_dict(ckpt["model_state_dict"])
            if "optimizer_state_dict" in ckpt:
                self.optimizer.load_state_dict(ckpt["optimizer_state_dict"])
        else:
            self.model.load_state_dict(ckpt)
        print(f"[ckpt] LOADED {target.resolve()}")
        return True

    def _write_checkpoint(self, path: Path | None, loss: float, extra: dict[str, Any] | None = None) -> None:
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "loss": float(loss),
            "model_state_dict": self.model.state_dict(),
            "optimizer_state_dict": self.optimizer.state_dict(),
        }
        if extra:
            payload.update(extra)

        tmp_path = Path("/tmp") / f"{path.name}.tmp.{os.getpid()}"
        torch.save(payload, tmp_path)
        shutil.move(str(tmp_path), str(path))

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
        self._write_checkpoint(self.latest_ckpt_path, mean_loss, extra=extra_ckpt)

        if epoch % self.every_n_epochs == 0:
            self._write_checkpoint(self.periodic_ckpt_path, mean_loss, extra=extra_ckpt)
            if self.preview_fn is not None:
                was_training = self.model.training
                self.model.eval()
                with torch.no_grad():
                    self.preview_fn(self.model, epoch, mean_loss, preview_payload)
                if was_training:
                    self.model.train()

        return mean_loss
