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

## Visualization



```python

from sun import show_panel_result



show_panel_result(

    [

        ((rgb + 1.0) * 0.5, "input"),

        ((masked_rgb + 1.0) * 0.5, "masked"),

        (mask, "mask"),

        ((comp + 1.0) * 0.5, "pred"),

    ],

    title=f"ep{epoch}",

    idx=0,

)

```



- `panels`: list of `(image, label)` pairs (tensors or NumPy arrays, 3D or 4D).

- Floats are clipped to `[0.0, 1.0]` and scaled to `uint8`; map `[-1.0, 1.0]` tensors with `(x + 1.0) * 0.5`.

- Single-channel inputs render as grayscale; `idx` selects the batch item.
