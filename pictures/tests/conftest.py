from pytest_factoryboy import register

from pictures.tests.factories import AuthorFactory, CollectionFactory, PictureFactory, TagFactory

register(AuthorFactory)
register(CollectionFactory)
register(PictureFactory)
register(TagFactory)
