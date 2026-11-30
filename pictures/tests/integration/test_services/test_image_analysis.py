from io import BytesIO
from unittest.mock import patch

import numpy as np
import pytest
from django.core.files import File
from PIL import Image, UnidentifiedImageError

from pictures.services import image_analysis as analysis
from pictures.tests.types import GrayscaleImageFactory, ImageFactory

# ---------------------------------------------------------------------
# load_image_for_analysis
# ---------------------------------------------------------------------


def test_load_image_returns_image_and_original_dimensions(image_factory: ImageFactory):
    file = image_factory(size=(800, 600))
    image, width, height = analysis.load_image_for_analysis(file)
    assert image.size == (800, 600)
    assert width == 800
    assert height == 600
    assert file.tell() == 0


def test_load_image_resizes_to_maximum_analysis_size(image_factory: ImageFactory):
    file = image_factory(size=(3000, 2000))
    image, width, height = analysis.load_image_for_analysis(file)
    assert (width, height) == (3000, 2000)
    assert image.size == (1500, 1000)


def test_load_image_preserves_aspect_ratio(image_factory: ImageFactory):
    file = image_factory(size=(3000, 1000))
    image, _, _ = analysis.load_image_for_analysis(file)
    assert image.size == (1500, 500)


def test_load_image_applies_exif_orientation():
    image = Image.new("RGB", (100, 200), (128, 128, 128))
    exif = image.getexif()
    exif[274] = 6  # Rotate 90 degrees clockwise.
    buffer = BytesIO()
    image.save(buffer, format="JPEG", exif=exif)
    buffer.seek(0)
    file = File(buffer, name="oriented.jpg")
    result, width, height = analysis.load_image_for_analysis(file)
    assert (width, height) == (200, 100)
    assert result.size == (200, 100)


def test_load_image_resets_file_pointer_after_failure():
    file = File(BytesIO(b"not an image"), name="invalid.jpg")
    with pytest.raises(UnidentifiedImageError):
        analysis.load_image_for_analysis(file)
    assert file.tell() == 0


# ---------------------------------------------------------------------
# score_resolution
# ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("width", "height", "expected"),
    [
        (500, 500, 0),  # 0.25 MP
        (1000, 500, 0),  # 0.5 MP
        (5000, 1000, 100),  # 5 MP
        (4000, 3000, 100),  # 12 MP
    ],
)
def test_score_resolution_boundaries(width, height, expected):
    assert analysis.score_resolution(width, height) == expected


def test_score_resolution_increases_with_megapixels():
    scores = [
        analysis.score_resolution(1000, 1000),
        analysis.score_resolution(2000, 1000),
        analysis.score_resolution(3000, 1000),
        analysis.score_resolution(4000, 1000),
    ]
    assert scores == sorted(scores)
    assert len(set(scores)) == len(scores)


# ---------------------------------------------------------------------
# get_image_sharpness
# ---------------------------------------------------------------------


def test_get_image_sharpness_returns_zero_for_uniform_image():
    image = Image.new("RGB", (100, 100), (128, 128, 128))
    assert analysis.get_image_sharpness(image) == 0.0


def test_get_image_sharpness_detects_edges(grayscale_image_factory: GrayscaleImageFactory):
    pixels = np.zeros((100, 100), dtype=np.uint8)
    pixels[:, 50:] = 255
    image = grayscale_image_factory(pixels)
    assert analysis.get_image_sharpness(image) > 0


# ---------------------------------------------------------------------
# score_sharpness
# ---------------------------------------------------------------------


@pytest.mark.parametrize(("sharpness", "expected"), [(0, 0), (10, 0), (3000, 100), (5000, 100)])
def test_score_sharpness_boundaries(sharpness, expected):
    assert analysis.score_sharpness(sharpness) == expected


def test_score_sharpness_increases_with_sharpness():
    scores = [analysis.score_sharpness(value) for value in (10, 50, 100, 500, 1000, 3000)]
    assert scores == sorted(scores)


# ---------------------------------------------------------------------
# get_image_clipping
# ---------------------------------------------------------------------


def test_get_image_clipping_returns_zero_for_midtones():
    image = Image.new("RGB", (10, 10), (128, 128, 128))
    shadow, highlight = analysis.get_image_clipping(image)
    assert shadow == 0
    assert highlight == 0


def test_get_image_clipping_counts_shadow_and_highlight_pixels(grayscale_image_factory: GrayscaleImageFactory):
    pixels = np.array([[0, 1, 2, 3], [252, 253, 254, 255]], dtype=np.uint8)
    image = grayscale_image_factory(pixels)
    shadow, highlight = analysis.get_image_clipping(image)
    assert shadow == pytest.approx(3 / 8 * 100)
    assert highlight == pytest.approx(3 / 8 * 100)


# ---------------------------------------------------------------------
# score_clipping
# ---------------------------------------------------------------------


def test_score_clipping_returns_100_without_clipping():
    assert analysis.score_clipping(0, 0) == 100


def test_score_clipping_decreases_with_clipping():
    scores = [
        analysis.score_clipping(shadow, highlight) for shadow, highlight in ((0, 0), (1, 0), (2, 0), (5, 0), (10, 0))
    ]
    assert scores == sorted(scores, reverse=True)


def test_score_clipping_is_bounded():
    assert 0 <= analysis.score_clipping(100, 100) <= 100


# ---------------------------------------------------------------------
# get_image_noise
# ---------------------------------------------------------------------


def test_get_image_noise_uses_estimate_sigma():
    image = Image.new("RGB", (100, 100), (128, 128, 128))
    with patch.object(analysis, "estimate_sigma", return_value=2.5) as estimate_sigma:
        result = analysis.get_image_noise(image)
    assert result == 2.5
    estimate_sigma.assert_called_once()
    kwargs = estimate_sigma.call_args.kwargs
    assert kwargs["channel_axis"] is None
    assert kwargs["average_sigmas"] is True


def test_get_image_noise_rejects_small_images():
    image = Image.new("RGB", (10, 100), (128, 128, 128))
    with pytest.raises(ValueError, match="too small"):
        analysis.get_image_noise(image)


# ---------------------------------------------------------------------
# score_noise
# ---------------------------------------------------------------------


@pytest.mark.parametrize(("noise", "expected"), [(0, 100), (0.25, 100), (12, 0), (20, 0)])
def test_score_noise_boundaries(noise, expected):
    assert analysis.score_noise(noise) == expected


def test_score_noise_decreases_with_noise():
    scores = [analysis.score_noise(value) for value in (0.25, 1, 3, 6, 9, 12)]
    assert scores == sorted(scores, reverse=True)


# ---------------------------------------------------------------------
# get_image_exposure
# ---------------------------------------------------------------------


def test_get_image_exposure_returns_median_luminance(grayscale_image_factory: GrayscaleImageFactory):
    pixels = np.array([[0, 50, 100], [150, 200, 250]], dtype=np.uint8)
    image = grayscale_image_factory(pixels)
    assert analysis.get_image_exposure(image) == 125.0


# ---------------------------------------------------------------------
# get_image_contrast
# ---------------------------------------------------------------------


def test_get_image_contrast_returns_95th_minus_5th_percentile(grayscale_image_factory: GrayscaleImageFactory):
    pixels = np.arange(100, dtype=np.uint8).reshape(10, 10)
    image = grayscale_image_factory(pixels)
    expected_low, expected_high = np.percentile(pixels, [5, 95])
    assert analysis.get_image_contrast(image) == pytest.approx(expected_high - expected_low)


def test_get_image_contrast_is_zero_for_uniform_image():
    image = Image.new("RGB", (100, 100), (128, 128, 128))
    assert analysis.get_image_contrast(image) == 0


# ---------------------------------------------------------------------
# analyze_image_quality
# ---------------------------------------------------------------------


def test_analyze_image_quality_returns_all_metrics(image_factory: ImageFactory):
    file = image_factory(size=(2000, 1000))
    with (
        patch.object(analysis, "get_image_sharpness", return_value=120.5),
        patch.object(analysis, "get_image_clipping", return_value=(1.25, 2.5)),
        patch.object(analysis, "get_image_noise", return_value=3.5),
        patch.object(analysis, "get_image_exposure", return_value=125.456),
        patch.object(analysis, "get_image_contrast", return_value=180.789),
        patch.object(analysis, "score_resolution", return_value=65),
        patch.object(analysis, "score_sharpness", return_value=72),
        patch.object(analysis, "score_clipping", return_value=90),
        patch.object(analysis, "score_noise", return_value=80),
    ):
        result = analysis.analyze_image_quality(file)
    assert result == {
        "width": 2000,
        "height": 1000,
        "megapixels": 2.0,
        "resolution_score": 65,
        "sharpness": 120.5,
        "sharpness_score": 72,
        "shadow_percentage": 1.25,
        "highlight_percentage": 2.5,
        "clipping_score": 90,
        "noise": 3.5,
        "noise_score": 80,
        "median_luminance": 125.46,
        "luminance_contrast": 180.79,
    }


def test_analyze_image_quality_uses_original_dimensions(image_factory: ImageFactory):
    file = image_factory(size=(3000, 2000))
    with (
        patch.object(analysis, "get_image_sharpness", return_value=100),
        patch.object(analysis, "get_image_clipping", return_value=(0, 0)),
        patch.object(analysis, "get_image_noise", return_value=1),
        patch.object(analysis, "get_image_exposure", return_value=128),
        patch.object(analysis, "get_image_contrast", return_value=100),
    ):
        result = analysis.analyze_image_quality(file)
    assert result["width"] == 3000
    assert result["height"] == 2000
    assert result["megapixels"] == 6.0
