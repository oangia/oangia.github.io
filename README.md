## `sun` 

### Video Processor

Recursively extracts raw RGB frames (original resolution, no resizing) from videos using static methods on `VideoProcessor`.

| Method | Purpose | Returns |
| --- | --- | --- |
| `frames_from_videos_dir(video_dir, fps=None, limit=None)` | Batch-loads frames across a directory with a **global** `limit` cap; skips unreadable files with `[warn]`. | `(all_frames, sources)` where `sources` is `[(filename, per_video_frame_idx), ...]` |
| `video_to_frames(path, fps=None, limit=None)` | Extracts frames from one video at `fps` sampling (`None` = all frames). | `list[np.ndarray]` (H×W×3 RGB) |
| `find_video_files(video_dir, exts=VIDEO_EXTS)` | Recursively collects matching video paths. | `list[Path]` |

> Example: `VideoProcessor.frames_from_videos_dir(video_dir="/content/drive/MyDrive/ai/huib", fps=0.1, limit=10)`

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



### Visualization

Helpers in `visualization.py` for inspecting raw video frames and side-by-side model outputs (supports NumPy arrays and PyTorch tensors, converting CHW/batched/float inputs to displayable images).

| Function | Purpose | Returns |
| --- | --- | --- |
| `display_frames(frames, cols=8, sources=None, figsize_scale=2.0)` | Plots frames in a grid; if `sources` is passed, titles tiles as `filename:0000`, otherwise by index. | `None` (renders and closes figure) |
| `show_panel_result(panels, title="", idx=0, figsize_scale=3.0)` | Renders `(image, label)` pairs side by side for batch index `idx` (handles grayscale and RGB). | `None` (renders and closes figure) |
| `to_img(x, idx=0)` | Normalizes a tensor or array to an H×W or H×W×3 `uint8` image. | `np.ndarray` |

> Example: `display_frames(frames, sources=sources)` — pairs directly with `VideoProcessor.frames_from_videos_dir(...)`.
