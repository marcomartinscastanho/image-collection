import pytest
from django.core.exceptions import ValidationError

from pictures.models import Author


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
