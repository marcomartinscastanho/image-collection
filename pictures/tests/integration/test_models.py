from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from pytest_mock import MockerFixture

from pictures.models import Author, Collection, Picture, Tag, original_image_path, thumbnail_path

### AUTHOR


@pytest.mark.django_db
def test_author_defaults(author_factory) -> None:
    author: Author = author_factory()
    assert author.status == Author.Status.ACTIVE
    assert author.source_type == Author.SourceType.MODEL


@pytest.mark.django_db
def test_author_handle_is_unique(author_factory) -> None:
    author_factory(handle="example")
    with pytest.raises(ValidationError):
        Author.objects.create(handle="example", name="Another Author", page="https://example.com/example")


@pytest.mark.django_db
def test_author_handle_is_case_insensitive(author_factory) -> None:
    author_factory(handle="Example")
    with pytest.raises(ValidationError):
        Author.objects.create(handle="example", name="Another Author", page="https://example.com/example")


@pytest.mark.django_db
def test_author_can_have_empty_name(author_factory) -> None:
    author: Author = author_factory(name="")
    assert author.name == ""


@pytest.mark.django_db
def test_author_rejects_invalid_status(author: Author) -> None:
    author.status = "unknown"
    with pytest.raises(ValidationError):
        author.save()


@pytest.mark.django_db
def test_author_generates_default_page() -> None:
    author = Author.objects.create(handle="example", page="")
    assert author.page == "https://example.com/example"


@pytest.mark.django_db
def test_author_str(author_factory) -> None:
    author: Author = author_factory(handle="example")
    assert str(author) == "example"


### COLLECTION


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


### PICTURE


@pytest.mark.django_db
def test_picture_str(picture: Picture) -> None:
    assert str(picture) == f"Picture #{picture.pk}"


@pytest.mark.django_db
def test_pictures_are_ordered_by_collection_and_position(collection_factory, picture_factory) -> None:
    first_collection = collection_factory(id="collection-a")
    second_collection = collection_factory(id="collection-b")
    first = picture_factory(collection=first_collection, position=1)
    second = picture_factory(collection=first_collection, position=2)
    third = picture_factory(collection=second_collection, position=1)
    pictures = list(Picture.objects.all())
    assert pictures == [first, second, third]


@pytest.mark.django_db
def test_picture_can_have_multiple_tags(picture: Picture, tag_factory) -> None:
    nature: Tag = tag_factory(name="nature")
    landscape: Tag = tag_factory(name="landscape")
    picture.tags.add(nature, landscape)
    assert set(picture.tags.all()) == {nature, landscape}
    assert picture in nature.pictures.all()


@pytest.mark.django_db
def test_thumbnail_path(picture: Picture) -> None:
    assert thumbnail_path(picture, "image.jpg") == (f"pictures/thumbnails/{picture.collection.author}/image.jpg")


@pytest.mark.django_db
def test_original_image_path(picture: Picture) -> None:
    assert original_image_path(picture, "image.jpg") == (f"pictures/originals/{picture.collection.author}/image.jpg")


@pytest.mark.django_db
@pytest.mark.parametrize(("sha256", "phash"), [("a" * 64, "b" * 16), (None, "b" * 16), ("a" * 64, None), (None, None)])
def test_picture_populates_hashes_when_either_is_missing(
    picture_factory, mocker: MockerFixture, sha256: str | None, phash: str | None
) -> None:
    populate_hashes = mocker.patch.object(Picture, "populate_hashes")
    picture_factory(sha256=sha256, phash=phash)
    if sha256 is None or phash is None:
        populate_hashes.assert_called_once()
    else:
        populate_hashes.assert_not_called()


@pytest.mark.django_db
def test_picture_does_not_recalculate_existing_hashes(picture_factory, mocker: MockerFixture) -> None:
    populate_hashes = mocker.patch.object(Picture, "populate_hashes")
    picture: Picture = picture_factory(sha256="a" * 64, phash="b" * 16)
    picture.save()
    populate_hashes.assert_not_called()


@pytest.mark.django_db
def test_populate_hashes_sets_hash_values(picture_factory, mocker: MockerFixture) -> None:
    mocker.patch("pictures.utils.calculate_hash", return_value="a" * 64)
    mocker.patch("pictures.utils.calculate_phash", return_value="b" * 16)
    picture: Picture = picture_factory(sha256=None, phash=None)
    picture.populate_hashes()
    assert picture.sha256 == "a" * 64
    assert picture.phash == "b" * 16


@pytest.mark.django_db
def test_picture_sha256_is_unique(picture_factory) -> None:
    picture_factory(sha256="a" * 64, phash="b" * 16)
    with pytest.raises(IntegrityError), transaction.atomic():
        picture_factory(sha256="a" * 64, phash="c" * 16)


@pytest.mark.django_db
def test_picture_phash_is_not_unique(picture_factory, collection) -> None:
    first: Picture = picture_factory(collection=collection, sha256="a" * 64, phash="b" * 16)
    second: Picture = picture_factory(collection=collection, sha256="c" * 64, phash="b" * 16)
    assert first.phash == second.phash


### TAG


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
