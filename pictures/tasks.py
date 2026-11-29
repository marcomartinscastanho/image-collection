from celery import shared_task
from django.core.files.base import ContentFile


def create_image_fetching_tasks(collection_id: str, pictures_data: list[dict[str, str]]):
    for position, picture_data in enumerate(pictures_data, 1):
        create_picture.delay(
            collection_id=collection_id,
            position=position,
            thumbnail_url=picture_data["thumbnail"],
            original_url=picture_data["original"],
        )


# TODO: setup retries
@shared_task()
def create_picture(collection_id: str, position: int, thumbnail_url: str, original_url: str):
    from pictures.models import Picture
    from pictures.utils import fetch_image

    picture = Picture(collection_id=collection_id, position=position)

    def fetch_and_set_image(field: str, url: str):
        filename, content = fetch_image(url)
        if isinstance(content, (bytes, bytearray, memoryview)):
            content = ContentFile(bytes(content), name=filename)
        getattr(picture, field).save(filename, content, save=False)

    for field, url in {"thumbnail": thumbnail_url, "original": original_url}.items():
        fetch_and_set_image(field, url)
    picture.save()
