import os
from pathlib import Path
import shutil
import torch
import torch.nn as nn


class Checkpoint:
    def __init__(self, model: nn.Module, path: Path | str, device: torch.device | str = "cpu") -> None:
        self.model = model
        self.path = Path(path)
        self.device = torch.device(device)

    def load(self) -> dict[str, torch.Tensor] | None:
        if not self.path.exists():
            return None
        try:
            sd = torch.load(self.path, map_location=self.device, weights_only=True)
        except TypeError:
            sd = torch.load(self.path, map_location=self.device)
        self.model.load_state_dict(sd)
        return sd

    def save(self) -> Path:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.parent / f".{self.path.name}.tmp.{os.getpid()}"
        try:
            torch.save(self.model.state_dict(), tmp)
            try:
                os.replace(tmp, self.path)
            except OSError:
                shutil.move(str(tmp), str(self.path))
        finally:
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass
        return self.path
