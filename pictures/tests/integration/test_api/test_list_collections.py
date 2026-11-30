import pytest
from django.urls import reverse
from rest_framework import status

from pictures.models import Collection
from tests.clients import APIClient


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
