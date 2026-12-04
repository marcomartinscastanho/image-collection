import pytest
from django.urls import reverse
from pytest_mock import MockerFixture
from rest_framework import status
from rest_framework.response import Response

from pictures.models import Picture, Tag
from tests.clients import APIClient


def get_results(response: Response) -> list:
    return response.data.get("results", response.data)


@pytest.mark.django_db
class TestRandomPicturesAPIView:
    url_name = "list-random-pictures"

    def test_returns_pictures(self, api_client: APIClient, picture_factory, image_factory, mocker: MockerFixture):
        first: Picture = picture_factory(original=image_factory(color=(255, 0, 0)))
        second: Picture = picture_factory(original=image_factory(color=(0, 255, 0)))
        mocker.patch("pictures.serializers.recommend_tags", return_value=[])
        api_client.authenticate()
        response = api_client.get(reverse(self.url_name))
        assert response.status_code == status.HTTP_200_OK
        results = get_results(response)
        assert {item["id"] for item in results} == {first.pk, second.pk}
        for item in results:
            assert "url" in item
            assert "author" in item
            assert "collection" in item
            assert "tags" in item
            assert "recommended_tags" in item

    @pytest.mark.parametrize(("query_param", "value"), [("tags__name", "portrait"), ("tags__name__iexact", "PORTRAIT")])
    def test_filters_by_tag(
        self,
        api_client: APIClient,
        picture_factory,
        image_factory,
        tag_factory,
        mocker: MockerFixture,
        query_param: str,
        value: str,
    ):
        portrait: Tag = tag_factory(name="portrait")
        fashion: Tag = tag_factory(name="fashion")
        first: Picture = picture_factory(original=image_factory(color=(255, 0, 0)))
        first.tags.add(portrait)
        second: Picture = picture_factory(original=image_factory(color=(0, 255, 0)))
        second.tags.add(fashion)
        mocker.patch("pictures.serializers.recommend_tags", return_value=[])
        api_client.authenticate()
        response = api_client.get(reverse(self.url_name), {query_param: value})
        assert response.status_code == status.HTTP_200_OK
        results = get_results(response)
        assert {item["id"] for item in results} == {first.pk}

    def test_requires_authentication(self, api_client: APIClient):
        response = api_client.get(reverse(self.url_name))
        assert response.status_code in (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN)
