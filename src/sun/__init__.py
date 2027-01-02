from .video import VideoProcessor
from .image import ImageProcessor
from .vizualization import show_panel_result, display_frames

from .data_facede import DataFacade
from .masks import random_inpaint_mask
from .losses import InpaintingLoss, LossConfig
from .model import DiTInpaintBackbone
from .checkpoint import Checkpoint

import cv2
import numpy as np
from IPython.display import Image as IPyImage, display


def show_image(source) -> None:
    if isinstance(source, np.ndarray):
        arr = source
        if arr.dtype != np.uint8:
            if np.issubdtype(arr.dtype, np.floating):
                scale = 255.0 if float(arr.max()) <= 1.0 else 1.0
                arr = np.clip(arr * scale, 0, 255).astype(np.uint8)
            else:
                arr = np.clip(arr, 0, 255).astype(np.uint8)

        if arr.ndim == 3 and arr.shape[2] == 3:
            arr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        elif arr.ndim == 3 and arr.shape[2] == 4:
            arr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGRA)

        ok, encoded = cv2.imencode(".png", arr)
        if not ok:
            raise ValueError("Failed to encode ndarray as PNG.")
        display(IPyImage(data=encoded.tobytes()))
        return

    display(IPyImage(filename=str(source)))
