import pytest
from django.utils import timezone
from pytest_mock import MockerFixture

from pictures.models import Picture
from pictures.services.image_analysis import ANALYSIS_VERSION
from pictures.tasks import analyze_picture_quality_task


@pytest.mark.django_db
def test_analyze_picture_quality_task_updates_picture(picture_factory, image_factory, mocker: MockerFixture):
    picture: Picture = picture_factory(
        width=None, height=None, analysis_version=None, analyzed_at=None, original=image_factory()
    )
    metrics = {
        "width": 1920,
        "height": 1080,
        "megapixels": 2.07,
        "resolution_score": 65,
        "sharpness": 120.5,
        "sharpness_score": 72,
        "shadow_percentage": 1.5,
        "highlight_percentage": 2.0,
        "clipping_score": 90,
        "noise": 3.2,
        "noise_score": 80,
        "median_luminance": 125.0,
        "luminance_contrast": 180.0,
    }
    analyze_mock = mocker.patch("pictures.services.image_analysis.analyze_image_quality", return_value=metrics)
    now = timezone.now()
    mocker.patch("pictures.tasks.timezone.now", return_value=now)
    analyze_picture_quality_task.run(picture.pk)
    picture.refresh_from_db()
    analyze_mock.assert_called_once_with(picture.original)
    for field, expected in metrics.items():
        assert getattr(picture, field) == expected
    assert picture.analysis_version == ANALYSIS_VERSION
    assert picture.analyzed_at == now


@pytest.mark.django_db
def test_analyze_picture_quality_task_does_nothing_if_picture_does_not_exist(mocker: MockerFixture):
    analyze_mock = mocker.patch("pictures.services.image_analysis.analyze_image_quality")
    analyze_picture_quality_task.run(999999)
    analyze_mock.assert_not_called()


@pytest.mark.django_db
def test_analyze_picture_quality_task_raises_if_original_is_missing(picture_factory, mocker: MockerFixture):
    picture = picture_factory(original=None)
    analyze_mock = mocker.patch("pictures.services.image_analysis.analyze_image_quality")
    with pytest.raises(ValueError, match=f"Picture {picture.pk} has no original image"):
        analyze_picture_quality_task.run(picture.pk)
    analyze_mock.assert_not_called()
