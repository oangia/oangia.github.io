from collections.abc import Callable
import os
from pathlib import Path
import shutil
from typing import Any

import torch
import torch.nn as nn


class CheckpointError(RuntimeError):
    """Raised when a checkpoint file cannot be loaded or is corrupt."""


class Checkpoint:
    """Handles saving and loading PyTorch model/optimizer checkpoints."""

    def __init__(
        self,
        model: nn.Module,
        optimizer: torch.optim.Optimizer | None = None,
        device: torch.device | str = "cpu",
        *,
        latest_path: Path | str | None = None,
        periodic_path: Path | str | None = None,
        tmp_dir: Path | str = Path("/tmp"),
    ) -> None:
        self.model = model
        self.optimizer = optimizer
        self.device = torch.device(device)
        self.latest_path = Path(latest_path) if latest_path is not None else None
        self.periodic_path = Path(periodic_path) if periodic_path is not None else None
        self.tmp_dir = Path(tmp_dir)

    def load(self, path: Path | str | None = None) -> dict[str, Any] | None:
        """Load checkpoint if present; raise CheckpointError if corrupt."""
        target = Path(path) if path is not None else self.latest_path
        if target is None or not target.exists():
            print(f"[ckpt] none found at {target.resolve() if target else None} (fresh)")
            return None

        try:
            ckpt = torch.load(target, map_location=self.device)
        except Exception as exc:
            raise CheckpointError(f"[ckpt] CORRUPT at {target.resolve()}: {exc}") from exc

        if isinstance(ckpt, dict) and "model_state_dict" in ckpt:
            try:
                self.model.load_state_dict(ckpt["model_state_dict"])
                if self.optimizer is not None and "optimizer_state_dict" in ckpt:
                    self.optimizer.load_state_dict(ckpt["optimizer_state_dict"])
            except Exception as exc:
                raise CheckpointError(
                    f"[ckpt] INVALID STATE at {target.resolve()}: {exc}"
                ) from exc
            print(f"[ckpt] LOADED {target.resolve()}")
            return ckpt

        try:
            self.model.load_state_dict(ckpt)
        except Exception as exc:
            raise CheckpointError(
                f"[ckpt] INVALID WEIGHTS at {target.resolve()}: {exc}"
            ) from exc

        print(f"[ckpt] LOADED {target.resolve()}")
        return {"model_state_dict": ckpt}

    def save(
        self,
        path: Path | str | None,
        *,
        loss: float | None = None,
        extra: dict[str, Any] | None = None,
    ) -> Path | None:
        """Atomically write a checkpoint to disk."""
        target = Path(path) if path is not None else self.latest_path
        if target is None:
            return None

        target.parent.mkdir(parents=True, exist_ok=True)
        payload: dict[str, Any] = {
            "model_state_dict": self.model.state_dict(),
        }
        if self.optimizer is not None:
            payload["optimizer_state_dict"] = self.optimizer.state_dict()
        if loss is not None:
            payload["loss"] = float(loss)
        if extra:
            payload.update(extra)

        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        tmp_path = self.tmp_dir / f"{target.name}.tmp.{os.getpid()}"
        torch.save(payload, tmp_path)
        shutil.move(str(tmp_path), str(target))
        return target

    def save_latest(
        self,
        *,
        loss: float | None = None,
        extra: dict[str, Any] | None = None,
    ) -> Path | None:
        return self.save(self.latest_path, loss=loss, extra=extra)

    def save_periodic(
        self,
        *,
        loss: float | None = None,
        extra: dict[str, Any] | None = None,
    ) -> Path | None:
        return self.save(self.periodic_path, loss=loss, extra=extra)
