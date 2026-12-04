import pytest
from django.urls import reverse
from pytest_mock import MockerFixture
from rest_framework import status

from pictures.models import Picture, Tag
from tests.clients import APIClient


@pytest.mark.django_db
class TestGetPictureAPIView:
    url_name = "get-picture"

    def test_returns_picture_details(
        self, api_client: APIClient, picture_factory, image_factory, tag_factory, mocker: MockerFixture
    ):
        picture: Picture = picture_factory(original=image_factory(color=(255, 0, 0)))
        portrait: Tag = tag_factory(name="portrait")
        recommended: Tag = tag_factory(name="fashion")
        picture.tags.add(portrait)
        recommend_tags = mocker.patch("pictures.serializers.recommend_tags", return_value=[recommended])
        api_client.authenticate()
        response = api_client.get(reverse(self.url_name, kwargs={"pk": picture.pk}))
        assert response.status_code == status.HTTP_200_OK
        assert response.data["id"] == picture.pk
        assert response.data["tags"] == ["portrait"]
        assert response.data["recommended_tags"] == ["fashion"]
        assert response.data["author"]["handle"] == picture.collection.author.handle
        assert response.data["collection"]["id"] == picture.collection_id
        assert response.data["change_url"] == reverse("admin:pictures_picture_change", args=[picture.pk])
        assert response.data["author"]["change_url"] == reverse(
            "admin:pictures_author_change", args=[picture.collection.author.pk]
        )
        assert response.data["collection"]["change_url"] == reverse(
            "admin:pictures_collection_change", args=[picture.collection.pk]
        )
        recommend_tags.assert_called_once_with(picture, limit=7)

    def test_returns_404_for_nonexistent_picture(self, api_client: APIClient):
        api_client.authenticate()
        response = api_client.get(reverse(self.url_name, kwargs={"pk": 999999}))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_requires_authentication(self, api_client: APIClient):
        response = api_client.get(reverse(self.url_name, kwargs={"pk": 1}))
        assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)
