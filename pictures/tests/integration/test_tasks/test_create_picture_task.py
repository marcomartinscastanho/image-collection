import pytest
from pytest_mock import MockerFixture

from pictures.models import Collection, Picture
from pictures.tasks import create_picture_task


@pytest.mark.django_db
def test_create_picture_task(collection: Collection, mocker: MockerFixture, media_root) -> None:
    mocker.patch(
        "pictures.utils.fetch_image",
        side_effect=[("thumbnail.jpg", b"thumbnail content"), ("original.jpg", b"original content")],
    )
    mocker.patch.object(Picture, "populate_hashes")
    mocker.patch("pictures.tasks.analyze_picture_quality_task.delay")
    picture_id = create_picture_task.run(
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
