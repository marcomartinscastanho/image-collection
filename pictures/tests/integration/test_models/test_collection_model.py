from datetime import timedelta

import pytest
from django.utils import timezone

from pictures.models import Author, Collection, Picture


@pytest.mark.django_db
def test_collection_str(collection_factory) -> None:
    collection: Collection = collection_factory(source="https://example.com/collection/123")
    assert str(collection) == "https://example.com/collection/123"


@pytest.mark.django_db
def test_collection_belongs_to_author(collection_factory, author: Author) -> None:
    collection: Collection = collection_factory(author=author)
    assert collection.author == author
    assert collection in author.collections.all()


@pytest.mark.django_db
def test_collections_are_ordered_by_publication_date(collection_factory) -> None:
    now = timezone.now()
    older = collection_factory(published_at=now - timedelta(days=2))
    newer = collection_factory(published_at=now - timedelta(days=1))
    newest = collection_factory(published_at=now)
    assert list(Collection.objects.all()) == [newest, newer, older]


@pytest.mark.django_db
def test_deleting_author_deletes_collections(author: Author, collection_factory) -> None:
    collection = collection_factory(author=author)
    author.delete()
    assert not Collection.objects.filter(pk=collection.pk).exists()


@pytest.mark.django_db
def test_deleting_collection_deletes_pictures(collection: Collection, picture_factory) -> None:
    picture = picture_factory(collection=collection)
    collection.delete()
    assert not Picture.objects.filter(pk=picture.pk).exists()
