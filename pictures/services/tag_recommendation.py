from collections import Counter

from pictures.models import Picture, Tag


def get_collection_tag_scores(picture: Picture) -> Counter[str]:
    count = Counter(
        picture.collection.pictures.exclude(pk=picture.pk)
        .exclude(tags__name__isnull=True)
        .values_list("tags__name", flat=True)
    )
    return count


def get_author_tag_scores(picture: Picture) -> Counter[str]:
    count = Counter(
        Picture.objects.filter(collection__author=picture.collection.author)
        .exclude(collection=picture.collection)
        .exclude(tags__name__isnull=True)
        .values_list("tags__name", flat=True)
    )
    return count


def get_shared_tag_scores(picture: Picture) -> Counter[str]:
    existing_tags = picture.tags.values_list("name", flat=True)
    shared_pictures = Picture.objects.filter(tags__name__in=existing_tags).exclude(pk=picture.pk).distinct()
    recommended_tags = (
        shared_pictures.values_list("tags__name", flat=True)
        .exclude(tags__name__in=existing_tags)
        .exclude(tags__name__isnull=True)
    )
    count = Counter(recommended_tags)
    return count


def recommend_tags(picture: Picture, limit: int = 4) -> list[Tag]:
    if limit <= 0:
        return []
    criteria = (
        get_collection_tag_scores(picture),
        get_author_tag_scores(picture),
        get_shared_tag_scores(picture),
    )
    scores: dict[str, list[float]] = {}
    for index, counter in enumerate(criteria):
        for tag_name, score in counter.items():
            scores.setdefault(tag_name, [0.0] * len(criteria))
            scores[tag_name][index] += score
    existing_tags = set(picture.tags.values_list("name", flat=True))
    ranked = sorted(
        ((tag_name, tuple(tag_scores)) for tag_name, tag_scores in scores.items() if tag_name not in existing_tags),
        key=lambda item: (item[1], item[0]),
        reverse=True,
    )
    tag_names = [tag_name for tag_name, _ in ranked[:limit]]
    tags_by_name = {tag.name: tag for tag in Tag.objects.filter(name__in=tag_names)}
    return [tags_by_name[name] for name in tag_names if name in tags_by_name]
