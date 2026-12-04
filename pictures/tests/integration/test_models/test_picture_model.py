import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from pytest_mock import MockerFixture

from pictures.models import Picture, Tag, original_image_path, thumbnail_path


@pytest.mark.django_db
def test_picture_str(picture: Picture) -> None:
    assert str(picture) == f"Picture #{picture.pk}"


@pytest.mark.django_db
def test_pictures_are_ordered_by_collection_and_position(collection_factory, picture_factory) -> None:
    first_collection = collection_factory(id="collection-a")
    second_collection = collection_factory(id="collection-b")
    first = picture_factory(collection=first_collection, position=1)
    second = picture_factory(collection=first_collection, position=2)
    third = picture_factory(collection=second_collection, position=1)
    pictures = list(Picture.objects.all())
    assert pictures == [third, first, second]


@pytest.mark.django_db
def test_picture_can_have_multiple_tags(picture: Picture, tag_factory) -> None:
    nature: Tag = tag_factory(name="nature")
    landscape: Tag = tag_factory(name="landscape")
    picture.tags.add(nature, landscape)
    assert set(picture.tags.all()) == {nature, landscape}
    assert picture in nature.pictures.all()


@pytest.mark.django_db
def test_thumbnail_path(picture: Picture) -> None:
    assert thumbnail_path(picture, "image.jpg") == (f"pictures/thumbnails/{picture.collection.author}/image.jpg")


@pytest.mark.django_db
def test_original_image_path(picture: Picture) -> None:
    assert original_image_path(picture, "image.jpg") == (f"pictures/originals/{picture.collection.author}/image.jpg")


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("sha256", "phash"),
    [
        ("a" * 64, "b" * 16),
        (None, "b" * 16),
        ("a" * 64, None),
        (None, None),
    ],
)
def test_picture_populates_hashes_when_either_is_missing(
    picture_factory, mocker: MockerFixture, sha256: str | None, phash: str | None
) -> None:
    populate_hashes = mocker.patch.object(Picture, "populate_hashes")
    picture_factory(sha256=sha256, phash=phash)
    if sha256 is None or phash is None:
        populate_hashes.assert_called_once()
    else:
        populate_hashes.assert_not_called()


@pytest.mark.django_db
def test_picture_does_not_recalculate_existing_hashes(picture_factory, mocker: MockerFixture) -> None:
    populate_hashes = mocker.patch.object(Picture, "populate_hashes")
    picture: Picture = picture_factory(sha256="a" * 64, phash="b" * 16)
    picture.save()
    populate_hashes.assert_not_called()


@pytest.mark.django_db
class TestPicturePopulateHashes:
    def test_does_nothing_when_original_is_missing(self, picture_factory, mocker: MockerFixture):
        picture: Picture = picture_factory(original=None, sha256=None, phash=None)
        calculate_hash = mocker.patch("pictures.utils.calculate_hash")
        calculate_phash = mocker.patch("pictures.utils.calculate_phash")
        picture.populate_hashes()
        calculate_hash.assert_not_called()
        calculate_phash.assert_not_called()
        assert picture.sha256 is None
        assert picture.phash is None

    def test_populates_both_hashes(self, picture_factory, mocker: MockerFixture):
        picture: Picture = picture_factory(original="pictures/originals/test.jpg", sha256=None, phash=None)
        calculate_hash = mocker.patch("pictures.utils.calculate_hash", return_value="a" * 64)
        calculate_phash = mocker.patch("pictures.utils.calculate_phash", return_value="b" * 16)
        picture.populate_hashes()
        calculate_hash.assert_called_once_with(picture.original)
        calculate_phash.assert_called_once_with(picture.original)
        assert picture.sha256 == "a" * 64
        assert picture.phash == "b" * 16


@pytest.mark.django_db
def test_picture_sha256_is_unique(picture_factory) -> None:
    picture_factory(sha256="a" * 64, phash="b" * 16)
    with pytest.raises(IntegrityError), transaction.atomic():
        picture_factory(sha256="a" * 64, phash="c" * 16)


@pytest.mark.django_db
def test_picture_phash_is_not_unique(picture_factory, collection) -> None:
    first: Picture = picture_factory(collection=collection, sha256="a" * 64, phash="b" * 16)
    second: Picture = picture_factory(collection=collection, sha256="c" * 64, phash="b" * 16)
    assert first.phash == second.phash


@pytest.mark.django_db
def test_picture_stores_analysis_results(picture_factory):
    analyzed_at = timezone.now()
    picture: Picture = picture_factory(
        width=1920,
        height=1080,
        megapixels=2.07,
        resolution_score=65,
        sharpness=120.5,
        sharpness_score=72,
        shadow_percentage=1.5,
        highlight_percentage=2.0,
        clipping_score=90,
        noise=3.2,
        noise_score=80,
        median_luminance=125.0,
        luminance_contrast=180.0,
        analysis_version="1.0",
        analyzed_at=analyzed_at,
    )
    picture.refresh_from_db()
    assert picture.width == 1920
    assert picture.height == 1080
    assert picture.megapixels == pytest.approx(2.07)
    assert picture.resolution_score == 65
    assert picture.sharpness == pytest.approx(120.5)
    assert picture.sharpness_score == 72
    assert picture.shadow_percentage == pytest.approx(1.5)
    assert picture.highlight_percentage == pytest.approx(2.0)
    assert picture.clipping_score == 90
    assert picture.noise == pytest.approx(3.2)
    assert picture.noise_score == 80
    assert picture.median_luminance == pytest.approx(125.0)
    assert picture.luminance_contrast == pytest.approx(180.0)
    assert picture.analysis_version == "1.0"
    assert picture.analyzed_at == analyzed_at


@pytest.mark.django_db
def test_picture_can_exist_without_analysis(picture_factory):
    picture: Picture = picture_factory(width=None, height=None, analysis_version=None, analyzed_at=None)
    picture.refresh_from_db()
    assert picture.width is None
    assert picture.height is None
    assert picture.analysis_version is None
    assert picture.analyzed_at is None


@pytest.mark.django_db
@pytest.mark.parametrize("field", ["resolution_score", "sharpness_score", "clipping_score", "noise_score"])
def test_picture_score_cannot_exceed_100(picture_factory, field):
    picture: Picture = picture_factory(**{field: 101})
    with pytest.raises(ValidationError):
        picture.full_clean()
