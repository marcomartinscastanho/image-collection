from celery import shared_task
from django.core.files.base import ContentFile
from django.utils import timezone


@shared_task(
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    max_retries=5,
)
def create_picture_task(collection_id: str, position: int, thumbnail_url: str, original_url: str) -> int:
    from pictures.models import Picture
    from pictures.utils import fetch_image

    thumbnail_name, thumbnail_content = fetch_image(thumbnail_url)
    original_name, original_content = fetch_image(original_url)
    thumbnail = ContentFile(thumbnail_content, name=thumbnail_name)
    original = ContentFile(original_content, name=original_name)
    picture = Picture.objects.create(
        collection_id=collection_id, position=position, thumbnail=thumbnail, original=original
    )
    analyze_picture_quality_task.delay(picture.pk)
    return picture.pk


@shared_task
def analyze_picture_quality_task(picture_id: int) -> None:
    from pictures.models import Picture
    from pictures.services.image_analysis import ANALYSIS_VERSION, analyze_image_quality

    try:
        picture = Picture.objects.get(pk=picture_id)
    except Picture.DoesNotExist:
        return
    if not picture.original:
        raise ValueError(f"Picture {picture_id} has no original image")
    metrics = analyze_image_quality(picture.original)
    metrics.update({"analysis_version": ANALYSIS_VERSION, "analyzed_at": timezone.now()})
    Picture.objects.filter(pk=picture_id).update(**metrics)
