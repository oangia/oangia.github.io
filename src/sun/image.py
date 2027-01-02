from pathlib import Path
from typing import Optional, Tuple, Union
import cv2
import numpy as np
import torch


class ImageProcessor:
    """Lightweight OpenCV wrapper for basic image operations."""

    def __init__(self, image: Union[np.ndarray, str, Path], flags: int = cv2.IMREAD_UNCHANGED) -> None:
        if isinstance(image, (str, Path)):
            img = cv2.imread(str(image), flags)
            if img is None:
                raise FileNotFoundError(f"Could not read image: {image}")
            self.image = img
        else:
            if image is None or not isinstance(image, np.ndarray) or image.size == 0:
                raise ValueError("Image array is empty or None.")
            self.image = image.copy()

    @classmethod
    def from_file(cls, path: Union[str, Path], flags: int = cv2.IMREAD_UNCHANGED) -> "ImageProcessor":
        return cls(path, flags=flags)

    @property
    def shape(self) -> Tuple[int, ...]:
        return self.image.shape

    @property
    def size(self) -> Tuple[int, int]:
        """Return (width, height)."""
        h, w = self.image.shape[:2]
        return w, h

    def copy(self) -> "ImageProcessor":
        return ImageProcessor(self.image)

    def crop(self, x0: int, y0: int, x1: int, y1: int, pad: int = 0) -> "ImageProcessor":
        """Crop a bounding box (clamped to image bounds) with optional padding."""
        h, w = self.image.shape[:2]
        left = max(0, x0 - pad)
        top = max(0, y0 - pad)
        right = min(w, x1 + pad)
        bottom = min(h, y1 + pad)
        if right <= left or bottom <= top:
            raise ValueError(f"Invalid crop box after clamping: ({left}, {top}, {right}, {bottom})")
        return ImageProcessor(self.image[top:bottom, left:right])

    def to_frame(self, bgr: bool = False, keep_3ch: bool = False) -> np.ndarray:
        """Return image as a contiguous uint8 HWC frame (RGB by default)."""
        img = self.image
        if img.dtype != np.uint8:
            if np.issubdtype(img.dtype, np.floating):
                max_val = float(img.max()) if img.size else 1.0
                scale = 255.0 if max_val <= 1.0 else 1.0
                img = np.clip(img * scale, 0, 255).astype(np.uint8)
            else:
                img = np.clip(img, 0, 255).astype(np.uint8)

        if img.ndim == 2:
            out = cv2.cvtColor(img, cv2.COLOR_GRAY2RGB) if keep_3ch else img.copy()
        elif img.shape[2] == 3:
            out = img.copy() if bgr else cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        elif img.shape[2] == 4:
            code = cv2.COLOR_BGRA2BGR if bgr else cv2.COLOR_BGRA2RGB
            out = cv2.cvtColor(img, code)
        else:
            raise ValueError(f"Unsupported channel count for frame conversion: {img.shape}")

        return np.ascontiguousarray(out)
        
    def resize(
        self,
        width: Optional[int] = None,
        height: Optional[int] = None,
        keep_aspect: bool = True,
        interpolation: Optional[int] = None,
    ) -> "ImageProcessor":
        """Resize to (width, height), or scale one dimension while preserving aspect ratio."""
        h, w = self.image.shape[:2]
        if width is None and height is None:
            raise ValueError("Provide at least one of width or height.")

        if keep_aspect:
            if width is not None and height is None:
                scale = width / w
                target_w, target_h = width, max(1, int(round(h * scale)))
            elif height is not None and width is None:
                scale = height / h
                target_w, target_h = max(1, int(round(w * scale))), height
            else:
                scale = min(width / w, height / h)
                target_w, target_h = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
        else:
            target_w = width if width is not None else w
            target_h = height if height is not None else h

        if interpolation is None:
            interpolation = cv2.INTER_AREA if (target_w < w or target_h < h) else cv2.INTER_LINEAR

        resized = cv2.resize(self.image, (target_w, target_h), interpolation=interpolation)
        return ImageProcessor(resized)

    def gray(self, keep_3ch: bool = False) -> "ImageProcessor":
        """Convert to grayscale (handles BGR, BGRA, or already-gray images)."""
        if self.image.ndim == 2:
            gray_img = self.image.copy()
        elif self.image.shape[2] == 4:
            bgr = cv2.cvtColor(self.image, cv2.COLOR_BGRA2BGR)
            gray_img = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        else:
            gray_img = cv2.cvtColor(self.image, cv2.COLOR_BGR2GRAY)

        if keep_3ch:
            gray_img = cv2.cvtColor(gray_img, cv2.COLOR_GRAY2BGR)
        return ImageProcessor(gray_img)

    def edges(
        self,
        low_threshold: int = 100,
        high_threshold: int = 200,
        blur_ksize: int = 5,
    ) -> "ImageProcessor":
        """Detect edges with Canny after optional Gaussian blur."""
        gray_img = self.gray(keep_3ch=False).image
        if blur_ksize and blur_ksize > 1:
            if blur_ksize % 2 == 0:
                blur_ksize += 1
            gray_img = cv2.GaussianBlur(gray_img, (blur_ksize, blur_ksize), 0)
        edge_img = cv2.Canny(gray_img, low_threshold, high_threshold)
        return ImageProcessor(edge_img)

    def to_rgba(self, alpha_mask: Optional[np.ndarray] = None) -> "ImageProcessor":
        """Ensure 4-channel BGRA/RGBA array, optionally setting the alpha channel."""
        if self.image.ndim == 2:
            rgba = cv2.cvtColor(self.image, cv2.COLOR_GRAY2BGRA)
        elif self.image.shape[2] == 3:
            rgba = cv2.cvtColor(self.image, cv2.COLOR_BGR2BGRA)
        else:
            rgba = self.image.copy()

        if alpha_mask is not None:
            mask = np.asarray(alpha_mask)
            if mask.shape[:2] != rgba.shape[:2]:
                mask = cv2.resize(mask.astype(np.uint8), (rgba.shape[1], rgba.shape[0]), interpolation=cv2.INTER_NEAREST)
            if mask.dtype == bool:
                alpha = mask.astype(np.uint8) * 255
            elif mask.max() <= 1.0 and mask.dtype != np.uint8:
                alpha = (mask * 255).clip(0, 255).astype(np.uint8)
            else:
                alpha = mask.clip(0, 255).astype(np.uint8)
            rgba[..., 3] = alpha

        return ImageProcessor(rgba)

    def to_tensor(
        self,
        size: Optional[int] = None,
        interpolation: int = cv2.INTER_CUBIC,
        normalize: str = "minus1_1",
        device: Optional[Union[str, torch.device]] = None,
    ) -> torch.Tensor:
        """Convert image to CHW float32 tensor (default range [-1, 1])."""
        img = self.image
        if size is not None and img.shape[:2] != (size, size):
            img = cv2.resize(img, (size, size), interpolation=interpolation)

        if img.ndim == 2:
            tensor = torch.from_numpy(img).unsqueeze(0).to(dtype=torch.float32) / 255.0
        else:
            ch = img.shape[2]
            tensor = torch.from_numpy(img).permute(2, 0, 1).to(dtype=torch.float32) / 255.0

        if normalize == "minus1_1":
            tensor = tensor.mul(2.0).sub(1.0)
        elif normalize == "0_1":
            pass
        elif normalize == "none":
            tensor = tensor.mul(255.0)
        else:
            raise ValueError(f"Unsupported normalize mode: {normalize}")

        if device is not None:
            tensor = tensor.to(device)
        return tensor

    def save(self, path: Union[str, Path]) -> Path:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        ok = cv2.imwrite(str(out_path), self.image)
        if not ok:
            raise IOError(f"Failed to write image: {out_path}")
        return out_path
