import math
import torch

# ---------------------------------------------------------------------------
# Mask generation & tensor conversion
# ---------------------------------------------------------------------------
def _draw_box(mask: torch.Tensor, h: int, w: int) -> None:
    mh = int(torch.randint(max(2, h // 6), max(3, h // 2), (1,)).item())
    mw = int(torch.randint(max(2, w // 6), max(3, w // 2), (1,)).item())
    top = int(torch.randint(0, max(1, h - mh + 1), (1,)).item())
    left = int(torch.randint(0, max(1, w - mw + 1), (1,)).item())
    mask[top : top + mh, left : left + mw] = 1.0


def _draw_ellipse(mask: torch.Tensor, h: int, w: int) -> None:
    cy = float(torch.randint(0, h, (1,)).item())
    cx = float(torch.randint(0, w, (1,)).item())
    ry = float(torch.randint(max(3, h // 10), max(4, h // 3), (1,)).item())
    rx = float(torch.randint(max(3, w // 10), max(4, w // 3), (1,)).item())
    angle = float(torch.rand((1,)).item() * math.pi)

    yy, xx = torch.meshgrid(
        torch.arange(h, device=mask.device, dtype=torch.float32),
        torch.arange(w, device=mask.device, dtype=torch.float32),
        indexing="ij",
    )
    dy = yy - cy
    dx = xx - cx
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    u = dx * cos_a + dy * sin_a
    v = -dx * sin_a + dy * cos_a
    mask[(u / rx).pow(2) + (v / ry).pow(2) <= 1.0] = 1.0


def _draw_stroke(mask: torch.Tensor, h: int, w: int) -> None:
    n_pts = int(torch.randint(3, 8, (1,)).item())
    thickness = float(torch.randint(max(2, min(h, w) // 24), max(4, min(h, w) // 8), (1,)).item())

    pts_y = torch.randint(0, h, (n_pts,), dtype=torch.float32)
    pts_x = torch.randint(0, w, (n_pts,), dtype=torch.float32)

    yy, xx = torch.meshgrid(
        torch.arange(h, device=mask.device, dtype=torch.float32),
        torch.arange(w, device=mask.device, dtype=torch.float32),
        indexing="ij",
    )

    for i in range(n_pts - 1):
        y0, x0 = pts_y[i], pts_x[i]
        y1, x1 = pts_y[i + 1], pts_x[i + 1]
        seg_y, seg_x = y1 - y0, x1 - x0
        denom = seg_y * seg_y + seg_x * seg_x + 1e-6
        t = (((yy - y0) * seg_y + (xx - x0) * seg_x) / denom).clamp(0.0, 1.0)
        proj_y = y0 + t * seg_y
        proj_x = x0 + t * seg_x
        dist2 = (yy - proj_y).pow(2) + (xx - proj_x).pow(2)
        mask[dist2 <= thickness * thickness] = 1.0


def _draw_polygon(mask: torch.Tensor, h: int, w: int) -> None:
    n_verts = int(torch.randint(3, 7, (1,)).item())
    cy = float(torch.randint(h // 4, max(h // 4 + 1, 3 * h // 4), (1,)).item())
    cx = float(torch.randint(w // 4, max(w // 4 + 1, 3 * w // 4), (1,)).item())
    base_angles = torch.linspace(0, 2 * math.pi, steps=n_verts + 1)[:-1]
    angles = base_angles + (torch.rand((n_verts,)) - 0.5) * (math.pi / n_verts)
    radii_y = torch.rand((n_verts,)) * (h * 0.25) + (h * 0.08)
    radii_x = torch.rand((n_verts,)) * (w * 0.25) + (w * 0.08)

    poly_y = (cy + radii_y * torch.sin(angles)).clamp(0, h - 1)
    poly_x = (cx + radii_x * torch.cos(angles)).clamp(0, w - 1)

    # Scanline / winding fill using OpenCV-free ray-casting via numpy or simple bounding check
    yy, xx = torch.meshgrid(
        torch.arange(h, device=mask.device, dtype=torch.float32),
        torch.arange(w, device=mask.device, dtype=torch.float32),
        indexing="ij",
    )
    inside = torch.zeros((h, w), dtype=torch.bool)
    j = n_verts - 1
    for i in range(n_verts):
        yi, xi = poly_y[i], poly_x[i]
        yj, xj = poly_y[j], poly_x[j]
        cond = ((yi > yy) != (yj > yy)) & (
            xx < (xj - xi) * (yy - yi) / ((yj - yi) + 1e-6) + xi
        )
        inside ^= cond
        j = i
    mask[inside] = 1.0


def random_inpaint_mask(
    h: int,
    w: int,
    shape_weights: tuple[float, ...] = (0.30, 0.25, 0.30, 0.15),
) -> torch.Tensor:
    """Return a (1, h, w) binary mask with boxes, rotated ellipses, brush strokes, and polygons."""
    mask = torch.zeros((h, w), dtype=torch.float32)
    n_shapes = int(torch.randint(1, 5, (1,)).item())
    probs = torch.tensor(shape_weights, dtype=torch.float32)
    probs = probs / probs.sum()

    drawers = (_draw_box, _draw_ellipse, _draw_stroke, _draw_polygon)
    for _ in range(n_shapes):
        kind = int(torch.multinomial(probs, 1).item())
        drawers[kind](mask, h, w)

    return mask.unsqueeze(0)
