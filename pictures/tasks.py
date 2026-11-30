from celery import shared_task
from django.core.files.base import ContentFile

from pictures.models import Picture
from pictures.utils import fetch_image


def create_image_fetching_tasks(collection_id: str, pictures_data: list[dict[str, str]]):
    for position, picture_data in enumerate(pictures_data, 1):
        create_picture.delay(
            collection_id=collection_id,
            position=position,
            thumbnail_url=picture_data["thumbnail"],
            original_url=picture_data["original"],
        )


@shared_task(
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=5,
)
def create_picture(collection_id: str, position: int, thumbnail_url: str, original_url: str) -> int:
    thumbnail_name, thumbnail_content = fetch_image(thumbnail_url)
    original_name, original_content = fetch_image(original_url)
    thumbnail = ContentFile(thumbnail_content, name=thumbnail_name)
    original = ContentFile(original_content, name=original_name)
    picture = Picture.objects.create(
        collection_id=collection_id, position=position, thumbnail=thumbnail, original=original
    )
    return picture.pk
