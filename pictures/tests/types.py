from typing import Protocol

import numpy as np
from django.core.files import File
from PIL import Image


class ImageFactory(Protocol):
    def __call__(
        self,
        size: tuple[int, int] = (100, 100),
        color: tuple[int, int, int] = (128, 128, 128),
        image_format: str = "JPEG",
    ) -> File: ...


class GrayscaleImageFactory(Protocol):
    def __call__(self, array: np.ndarray) -> Image.Image: ...
