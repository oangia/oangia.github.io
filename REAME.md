## `sun` 

### Checkpoint

```python
from sun import Checkpoint

ckpt = Checkpoint(
    model,
    optimizer,
    device="cuda",
    latest_path="checkpoints/latest.pt",
    periodic_path="checkpoints/periodic.pt",
    tmp_dir="checkpoints/.tmp",
)

state = ckpt.load()  # None if missing; raises CheckpointError if corrupt

ckpt.save_latest(loss=loss, extra={"epoch": epoch})
ckpt.save_periodic(loss=loss, extra={"epoch": epoch})
ckpt.save("checkpoints/best.pt", loss=loss, extra={"epoch": epoch})
ckpt.load("checkpoints/periodic.pt")
```
