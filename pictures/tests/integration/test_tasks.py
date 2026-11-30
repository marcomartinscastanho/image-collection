import pytest
from pytest_mock import MockerFixture

from pictures.models import Collection, Picture
from pictures.tasks import create_image_fetching_tasks, create_picture


def test_create_image_fetching_tasks(mocker: MockerFixture) -> None:
    create_picture = mocker.patch("pictures.tasks.create_picture.delay")
    pictures_data = [
        {"thumbnail": "https://example.com/thumb1.jpg", "original": "https://example.com/original1.jpg"},
        {"thumbnail": "https://example.com/thumb2.jpg", "original": "https://example.com/original2.jpg"},
    ]
    create_image_fetching_tasks("collection-123", pictures_data)
    assert create_picture.call_count == 2
    create_picture.assert_any_call(
        collection_id="collection-123",
        position=1,
        thumbnail_url="https://example.com/thumb1.jpg",
        original_url="https://example.com/original1.jpg",
    )
    create_picture.assert_any_call(
        collection_id="collection-123",
        position=2,
        thumbnail_url="https://example.com/thumb2.jpg",
        original_url="https://example.com/original2.jpg",
    )


def test_create_image_fetching_tasks_with_no_pictures(mocker: MockerFixture) -> None:
    create_picture = mocker.patch("pictures.tasks.create_picture.delay")
    create_image_fetching_tasks("collection-123", [])
    create_picture.assert_not_called()


@pytest.mark.django_db
def test_create_picture(collection: Collection, mocker: MockerFixture, media_root) -> None:
    mocker.patch(
        "pictures.tasks.fetch_image",
        side_effect=[("thumbnail.jpg", b"thumbnail content"), ("original.jpg", b"original content")],
    )
    mocker.patch.object(Picture, "populate_hashes")
    picture_id = create_picture.run(
        collection_id=collection.pk,
        position=1,
        thumbnail_url="https://example.com/thumb.jpg",
        original_url="https://example.com/original.jpg",
    )
    picture = Picture.objects.get(pk=picture_id)
    assert picture.collection == collection
    assert picture.position == 1
    assert picture.thumbnail
    assert picture.original
    with picture.thumbnail.open("rb") as file:
        assert file.read() == b"thumbnail content"
    with picture.original.open("rb") as file:
        assert file.read() == b"original content"
