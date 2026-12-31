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

### Video Processor

Recursively extracts raw RGB frames (original resolution, no resizing) from videos using static methods on `VideoProcessor`.

| Method | Purpose | Returns |
| --- | --- | --- |
| `frames_from_videos_dir(video_dir, fps=None, limit=None, exts=VIDEO_EXTS)` | Batch-loads frames across a directory with a **global** `limit` cap; skips unreadable files with `[warn]`. | `(all_frames, sources)` where `sources` is `[(filename, per_video_frame_idx), ...]` |
| `video_to_frames(path, fps=None, limit=None)` | Extracts frames from one video at `fps` sampling (`None` = all frames). | `list[np.ndarray]` (H×W×3 RGB) |
| `find_video_files(video_dir, exts=VIDEO_EXTS)` | Recursively collects matching video paths. | `list[Path]` |

> Example: `VideoProcessor.frames_from_videos_dir(video_dir="/content/drive/MyDrive/ai/huib", fps=0.1, limit=10)`

