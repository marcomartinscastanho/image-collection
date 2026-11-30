import pytest
from pytest_factoryboy import register

from pictures.tests.factories import AuthorFactory, CollectionFactory, PictureFactory, TagFactory

register(AuthorFactory)
register(CollectionFactory)
register(PictureFactory)
register(TagFactory)


@pytest.fixture
def image_factory():
    from io import BytesIO

    from django.core.files import File
    from PIL import Image

    def make_image(
        size: tuple[int, int] = (100, 100),
        color: tuple[int, int, int] = (128, 128, 128),
        image_format: str = "JPEG",
    ) -> File:
        image = Image.new("RGB", size, color)
        buffer = BytesIO()
        image.save(buffer, format=image_format)
        buffer.seek(0)
        return File(buffer, name="test.jpg")

    return make_image


@pytest.fixture
def grayscale_image_factory():
    import numpy as np
    from PIL import Image

    def make_grayscale_image(array: np.ndarray) -> Image.Image:
        return Image.fromarray(array.astype(np.uint8), mode="L")

    return make_grayscale_image
