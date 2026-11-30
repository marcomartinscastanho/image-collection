import pytest
from django.db import IntegrityError, transaction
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
    assert pictures == [first, second, third]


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
def test_populate_hashes_sets_hash_values(picture_factory, mocker: MockerFixture) -> None:
    mocker.patch("pictures.utils.calculate_hash", return_value="a" * 64)
    mocker.patch("pictures.utils.calculate_phash", return_value="b" * 16)
    picture: Picture = picture_factory(sha256=None, phash=None)
    picture.populate_hashes()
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
