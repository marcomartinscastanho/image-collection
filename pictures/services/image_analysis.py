import math

import cv2
import numpy as np
from django.core.files import File
from PIL import Image, ImageOps
from skimage.restoration import estimate_sigma

ANALYSIS_VERSION = "1.0"
MAX_ANALYSIS_SIZE = (1500, 1500)


def load_image_for_analysis(file: File) -> tuple[Image.Image, int, int]:
    file.seek(0)
    try:
        with Image.open(file) as source:
            image = ImageOps.exif_transpose(source)
            width, height = image.size
            if width <= 0 or height <= 0:  # pragma: no cover
                raise ValueError("Invalid image dimensions")
            image = image.convert("RGB")
            image.thumbnail(MAX_ANALYSIS_SIZE)
            return image.copy(), width, height
    finally:
        file.seek(0)


def analyze_image_quality(file: File) -> dict[str, int | float]:
    image, width, height = load_image_for_analysis(file)
    try:
        megapixels = (width * height) / 1_000_000
        sharpness = get_image_sharpness(image)
        shadow_percentage, highlight_percentage = get_image_clipping(image)
        noise = get_image_noise(image)
        return {
            "width": width,
            "height": height,
            "megapixels": round(megapixels, 2),
            "resolution_score": score_resolution(width, height),
            "sharpness": sharpness,
            "sharpness_score": score_sharpness(sharpness),
            "shadow_percentage": round(shadow_percentage, 2),
            "highlight_percentage": round(highlight_percentage, 2),
            "clipping_score": score_clipping(shadow_percentage, highlight_percentage),
            "noise": noise,
            "noise_score": score_noise(noise),
            "median_luminance": round(get_image_exposure(image), 2),
            "luminance_contrast": round(get_image_contrast(image), 2),
        }
    finally:
        image.close()


def score_resolution(width: int, height: int) -> int:
    megapixels = (width * height) / 1_000_000
    min_mp = 0.5
    max_mp = 5.0
    if megapixels <= min_mp:
        return 0
    if megapixels >= max_mp:
        return 100
    score = math.log(megapixels / min_mp) / math.log(max_mp / min_mp) * 100
    return round(score)


def get_image_sharpness(image: Image.Image) -> float:
    gray = np.asarray(image.convert("L"), dtype=np.uint8)
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    return float(laplacian.var())


def score_sharpness(sharpness: float) -> int:
    min_sharpness = 10
    max_sharpness = 3000
    if sharpness <= min_sharpness:
        return 0
    if sharpness >= max_sharpness:
        return 100
    score = math.log(sharpness / min_sharpness) / math.log(max_sharpness / min_sharpness) * 100
    return round(score)


def get_image_clipping(image: Image.Image) -> tuple[float, float]:
    gray = np.asarray(image.convert("L"), dtype=np.uint8)
    total_pixels = gray.size
    shadow_pixels = np.count_nonzero(gray <= 2)
    highlight_pixels = np.count_nonzero(gray >= 253)
    shadow_percentage = shadow_pixels / total_pixels * 100
    highlight_percentage = highlight_pixels / total_pixels * 100
    return float(shadow_percentage), float(highlight_percentage)


def score_clipping(shadow_percentage: float, highlight_percentage: float) -> int:
    total_clipping = (shadow_percentage + highlight_percentage) / 100
    scale = 0.05
    score = 100 * math.exp(-total_clipping / scale)
    return round(max(0, min(100, score)))


def get_image_noise(image: Image.Image) -> float:
    gray = np.asarray(image.convert("L"), dtype=np.float32)
    if min(gray.shape) < 16:
        raise ValueError("Image is too small for noise estimation")
    return float(estimate_sigma(gray, channel_axis=None, average_sigmas=True))


def score_noise(noise: float) -> int:
    min_noise = 0.25
    max_noise = 12.0
    if noise <= min_noise:
        return 100
    if noise >= max_noise:
        return 0
    score = (1 - (noise - min_noise) / (max_noise - min_noise)) * 100
    return round(score)


def get_image_exposure(image: Image.Image) -> float:
    gray = np.asarray(image.convert("L"), dtype=np.uint8)
    return float(np.median(gray))


def get_image_contrast(image: Image.Image) -> float:
    gray = np.asarray(image.convert("L"), dtype=np.uint8)
    low, high = np.percentile(gray, [5, 95])
    return float(high - low)
