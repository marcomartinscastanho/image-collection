import pytest
from django.urls import reverse
from pytest_mock import MockerFixture
from rest_framework import status

from pictures.models import Author, Collection
from tests.clients import APIClient


@pytest.mark.django_db
def test_create_collection(api_client: APIClient, mocker: MockerFixture, django_capture_on_commit_callbacks) -> None:
    api_client.authenticate()
    schedule_tasks = mocker.patch("pictures.serializers.create_image_fetching_tasks")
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
        "pictures": [
            {"thumbnail": "https://example.com/thumb.jpg", "original": "https://example.com/original.jpg"},
        ],
    }
    with django_capture_on_commit_callbacks(execute=True):
        response = api_client.post(reverse("collection-list-create"), payload, format="json")
    assert response.status_code == status.HTTP_201_CREATED
    assert Collection.objects.count() == 1
    assert Author.objects.filter(handle="landscape_author").exists()
    assert response.data["id"] == "123"
    schedule_tasks.assert_called_once()


@pytest.mark.django_db
def test_create_collection_with_invalid_payload(api_client: APIClient) -> None:
    api_client.authenticate()
    response = api_client.post(reverse("collection-list-create"), {}, format="json")
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert Collection.objects.count() == 0
    assert Author.objects.count() == 0


@pytest.mark.django_db
def test_task_is_scheduled_after_commit(
    api_client: APIClient, mocker: MockerFixture, django_capture_on_commit_callbacks
) -> None:
    api_client.authenticate()
    schedule_tasks = mocker.patch("pictures.serializers.create_image_fetching_tasks")
    payload = {
        "id": "collection-123",
        "source": "https://example.com/source",
        "published_at": "2026-01-01T12:00:00Z",
        "author": {"handle": "landscape_author", "page": "https://example.com/author"},
        "pictures": [],
    }
    with django_capture_on_commit_callbacks(execute=True):
        response = api_client.post(reverse("collection-list-create"), payload, format="json")
        assert response.status_code == status.HTTP_201_CREATED
        schedule_tasks.assert_not_called()
    schedule_tasks.assert_called_once()


@pytest.mark.django_db
def test_create_collection_requires_authentication(api_client: APIClient) -> None:
    response = api_client.post(reverse("collection-list-create"), {}, format="json")
    assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)
    assert Collection.objects.count() == 0


@pytest.mark.django_db
def test_list_collections(api_client: APIClient, collection: Collection) -> None:
    api_client.authenticate()
    response = api_client.get(reverse("collection-list-create"))
    assert response.status_code == status.HTTP_200_OK
    assert response.data["count"] == 1
    assert response.data["next"] is None
    assert response.data["previous"] is None
    results = response.data["results"]
    assert len(results) == 1
    assert results[0]["id"] == collection.pk
    assert results[0]["author"]["handle"] == collection.author.handle
