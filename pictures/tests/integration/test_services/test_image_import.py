from pytest_mock import MockerFixture

from pictures.services.image_import import create_image_fetching_tasks


def test_create_image_fetching_tasks(mocker: MockerFixture) -> None:
    create_picture = mocker.patch("pictures.tasks.create_picture_task.delay")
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
    create_picture = mocker.patch("pictures.tasks.create_picture_task.delay")
    create_image_fetching_tasks("collection-123", [])
    create_picture.assert_not_called()
