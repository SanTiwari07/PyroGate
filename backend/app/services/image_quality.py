from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024
MAX_EDGE = 4096


def decode(raw: bytes) -> tuple[np.ndarray, float]:
    with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as image:
        if max(image.size) > MAX_EDGE or getattr(image, "is_animated", False):
            raise ValueError("Expected a single image up to 4096 pixels per edge")
        rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
    grayscale = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return rgb, float(cv2.Laplacian(grayscale, cv2.CV_64F).var())
