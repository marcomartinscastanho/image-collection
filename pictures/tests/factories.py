import factory
from django.utils import timezone

from pictures.models import Author, Collection, Picture, Tag


class AuthorFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Author

    handle = factory.Sequence(lambda n: f"author_{n}")
    name = factory.Faker("name")
    page = factory.LazyAttribute(lambda obj: f"https://example.com/{obj.handle}")


class CollectionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Collection

    id = factory.Sequence(lambda n: f"collection_{n}")
    author = factory.SubFactory(AuthorFactory)
    source = factory.Sequence(lambda n: f"https://example.com/collection/{n}")
    detail = factory.Faker("sentence")
    published_at = factory.LazyFunction(timezone.now)


class PictureFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Picture

    collection = factory.SubFactory(CollectionFactory)
    position = factory.Sequence(lambda n: n + 1)


class TagFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Tag

    name = factory.Sequence(lambda n: f"tag_{n}")
