import pytest
from django.urls import reverse
from rest_framework import status

from pictures.models import Picture, Tag
from tests.clients import APIClient


@pytest.mark.django_db
class TestAddPictureTagAPIView:
    url_name = "picture-add-tag"

    def test_adds_tag_to_picture(self, api_client: APIClient, picture: Picture):
        api_client.authenticate()
        response = api_client.post(reverse(self.url_name, kwargs={"pk": picture.pk}), {"tag": "portrait"})
        assert response.status_code == status.HTTP_200_OK
        assert response.data == {"tag": "portrait", "picture_id": picture.pk}
        assert picture.tags.filter(name="portrait").exists()
        assert Tag.objects.filter(name="portrait").count() == 1

    def test_does_not_duplicate_existing_tag(self, api_client: APIClient, picture: Picture, tag_factory):
        tag: Tag = tag_factory(name="portrait")
        picture.tags.add(tag)
        api_client.authenticate()
        response = api_client.post(reverse(self.url_name, kwargs={"pk": picture.pk}), {"tag": "portrait"})
        assert response.status_code == status.HTTP_200_OK
        assert response.data == {"tag": "portrait", "picture_id": picture.pk}
        assert picture.tags.filter(name="portrait").count() == 1
        assert Tag.objects.filter(name="portrait").count() == 1

    @pytest.mark.parametrize("payload", [{}, {"tag": ""}, {"tag": "x" * 101}])
    def test_rejects_invalid_payload(self, api_client: APIClient, picture: Picture, payload):
        api_client.authenticate()
        response = api_client.post(reverse(self.url_name, kwargs={"pk": picture.pk}), payload)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert not picture.tags.exists()

    def test_returns_404_for_nonexistent_picture(self, api_client: APIClient):
        api_client.authenticate()
        response = api_client.post(reverse(self.url_name, kwargs={"pk": 999999}), {"tag": "portrait"})
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert not Tag.objects.filter(name="portrait").exists()

    def test_requires_authentication(self, api_client: APIClient):
        response = api_client.post(reverse(self.url_name, kwargs={"pk": 1}), {"tag": "portrait"})
        assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)
