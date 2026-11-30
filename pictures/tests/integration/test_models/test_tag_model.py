import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from pictures.models import Picture, Tag


@pytest.mark.django_db
def test_tag_str(tag_factory) -> None:
    tag: Tag = tag_factory(name="nature")
    assert str(tag) == "nature"


@pytest.mark.django_db
def test_tag_name_is_unique(tag_factory) -> None:
    tag_factory(name="nature")
    with pytest.raises(IntegrityError), transaction.atomic():
        Tag.objects.create(name="nature")


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["nature", "black_and_white", "123", "café", "東京"])
def test_tag_accepts_valid_name(name: str) -> None:
    tag = Tag(name=name)
    tag.full_clean()


@pytest.mark.django_db
@pytest.mark.parametrize("name", ["", "two words", "with-hyphen", "#hashtag", "with.dot", "with/slash"])
def test_tag_rejects_invalid_name(name: str) -> None:
    tag = Tag(name=name)
    with pytest.raises(ValidationError):
        tag.full_clean()


@pytest.mark.django_db
def test_deleting_tag_does_not_delete_pictures(picture: Picture, tag: Tag) -> None:
    picture.tags.add(tag)
    tag.delete()
    assert Picture.objects.filter(pk=picture.pk).exists()
    assert picture.tags.count() == 0
