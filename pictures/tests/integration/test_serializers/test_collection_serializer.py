import pytest
from django.db import IntegrityError, transaction
from pytest_mock import MockerFixture

from pictures.models import Author, Collection
from pictures.serializers import CollectionSerializer


@pytest.mark.django_db
def test_collection_serializer_creates_author_and_collection(
    mocker: MockerFixture, django_capture_on_commit_callbacks
) -> None:
    schedule_tasks = mocker.patch("pictures.serializers.create_image_fetching_tasks")
    expected_pictures = [
        {"thumbnail": "https://example.com/thumb.jpg", "original": "https://example.com/original.jpg"},
    ]
    payload = {
        "id": "123",
        "source": "https://example.com/source",
        "detail": "A collection of landscapes",
        "published_at": "2026-01-01T12:00:00Z",
        "author": {
            "handle": "landscape_author",
            "name": "Landscape Author",
            "page": "https://example.com/landscape_author",
        },
        "pictures": expected_pictures,
    }
    serializer = CollectionSerializer(data=payload)
    assert serializer.is_valid(), serializer.errors
    with django_capture_on_commit_callbacks(execute=True):
        collection: Collection = serializer.save()
    assert Collection.objects.filter(pk="123").exists()
    assert Author.objects.filter(handle="landscape_author").exists()
    schedule_tasks.assert_called_once_with(collection.pk, expected_pictures)


@pytest.mark.django_db
def test_collection_serializer_reuses_existing_author(author_factory, mocker: MockerFixture) -> None:
    existing_author: Author = author_factory(handle="landscape_author", name="Original Name")
    mocker.patch("pictures.serializers.create_image_fetching_tasks")
    payload = {
        "id": "collection-123",
        "source": "https://example.com/source",
        "published_at": "2026-01-01T12:00:00Z",
        "author": {"handle": "landscape_author", "name": "New Name", "page": "https://example.com/new-page"},
        "pictures": [],
    }
    serializer = CollectionSerializer(data=payload)
    assert serializer.is_valid(), serializer.errors
    collection: Collection = serializer.save()
    existing_author.refresh_from_db()
    assert collection.author == existing_author
    assert existing_author.name == "Original Name"


@pytest.mark.django_db
def test_collection_serializer_uses_author_fields(mocker: MockerFixture) -> None:
    mocker.patch("pictures.serializers.create_image_fetching_tasks")
    payload = {
        "id": "collection-123",
        "source": "https://example.com/source",
        "published_at": "2026-01-01T12:00:00Z",
        "author": {
            "handle": "landscape_author",
            "name": "Landscape Author",
            "page": "https://example.com/landscape_author",
        },
        "pictures": [],
    }
    serializer = CollectionSerializer(data=payload)
    assert serializer.is_valid(), serializer.errors
    collection: Collection = serializer.save()
    assert collection.author.status == Author.Status.ACTIVE
    assert collection.author.source_type == Author.SourceType.MODEL


@pytest.mark.django_db
@pytest.mark.parametrize(("field", "value"), [("thumbnail", "not-a-url"), ("original", "not-a-url")])
def test_collection_serializer_rejects_invalid_picture_urls(field: str, value: str) -> None:
    payload = {
        "id": "collection-123",
        "source": "https://example.com/source",
        "published_at": "2026-01-01T12:00:00Z",
        "author": {"handle": "landscape_author", "page": "https://example.com/author"},
        "pictures": [
            {
                "thumbnail": "https://example.com/thumb.jpg",
                "original": "https://example.com/original.jpg",
                field: value,
            },
        ],
    }
    serializer = CollectionSerializer(data=payload)
    assert not serializer.is_valid()
    assert "pictures" in serializer.errors


@pytest.mark.django_db
def test_collection_serializer_does_not_schedule_tasks_on_rollback(
    mocker: MockerFixture, django_capture_on_commit_callbacks
) -> None:
    schedule_tasks = mocker.patch("pictures.serializers.create_image_fetching_tasks")
    payload = {
        "id": "collection-123",
        "source": "https://example.com/source",
        "published_at": "2026-01-01T12:00:00Z",
        "author": {"handle": "landscape_author", "page": "https://example.com/author"},
        "pictures": [],
    }
    serializer = CollectionSerializer(data=payload)
    assert serializer.is_valid(), serializer.errors
    with django_capture_on_commit_callbacks(execute=True), pytest.raises(RuntimeError), transaction.atomic():
        serializer.save()
        raise RuntimeError("Force rollback")
    schedule_tasks.assert_not_called()
    assert not Collection.objects.filter(pk="collection-123").exists()


@pytest.mark.django_db
def test_collection_serializer_rolls_back_author_creation_on_failure(collection_factory, mocker: MockerFixture) -> None:
    collection_factory(id="collection-123")
    mocker.patch("pictures.serializers.create_image_fetching_tasks")
    payload = {
        "id": "collection-123",
        "source": "https://example.com/source",
        "published_at": "2026-01-01T12:00:00Z",
        "author": {"handle": "new_author", "page": "https://example.com/new_author"},
        "pictures": [],
    }
    serializer = CollectionSerializer(data=payload)
    serializer.fields["id"].validators = []
    assert serializer.is_valid(), serializer.errors
    with pytest.raises(IntegrityError):
        serializer.save()
    assert not Author.objects.filter(handle="new_author").exists()
