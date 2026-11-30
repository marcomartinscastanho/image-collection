from pictures.tasks import create_picture_task


def create_image_fetching_tasks(collection_id: str, pictures_data: list[dict[str, str]]):
    for position, picture_data in enumerate(pictures_data, 1):
        create_picture_task.delay(
            collection_id=collection_id,
            position=position,
            thumbnail_url=picture_data["thumbnail"],
            original_url=picture_data["original"],
        )
