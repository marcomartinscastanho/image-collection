from celery import shared_task
from django.core.files.base import ContentFile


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
