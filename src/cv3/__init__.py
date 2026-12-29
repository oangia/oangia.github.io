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


def load_video_frames(video_path: Path, size: int = IMG_SIZE) -> list[np.ndarray]:
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path.resolve()}")

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise IOError(f"Failed to open video: {video_path.resolve()}")

    frames: list[np.ndarray] = []
    try:
        while True:
            ok, bgr = cap.read()
            if not ok or bgr is None:
                break
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            frames.append(cv2.resize(rgb, (size, size), interpolation=cv2.INTER_AREA))
    finally:
        cap.release()

    if not frames:
        raise RuntimeError(f"No frames read from video: {video_path.resolve()}")
    return frames


def make_box_inpaint_sample(
    tgt_rgb: np.ndarray,
    rng: random.Random,
    box_size: int = BOX_SIZE,
    box_min: int = BOX_MIN,
    box_max: int = BOX_MAX,
):
    tgt_t = torch.from_numpy(tgt_rgb).permute(2, 0, 1).float() / 255.0
    _, h, w = tgt_t.shape

    max_y = min(box_max, h - box_size)
    max_x = min(box_max, w - box_size)
    y0 = rng.randint(box_min, max_y)
    x0 = rng.randint(box_min, max_x)

    mask_t = torch.zeros((1, h, w), dtype=torch.float32)
    mask_t[:, y0 : y0 + box_size, x0 : x0 + box_size] = 1.0

    src_t = tgt_t.clone()
    src_t[:, y0 : y0 + box_size, x0 : x0 + box_size] = 0.0

    inp = torch.cat([src_t, mask_t], dim=0).unsqueeze(0)
    return inp, mask_t.unsqueeze(0), tgt_t.unsqueeze(0)
