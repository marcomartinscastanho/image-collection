from functools import partial

from django.db import transaction
from rest_framework import serializers

from pictures.models import Author, Collection, Picture
from pictures.tasks import create_image_fetching_tasks


class AuthorSerializer(serializers.ModelSerializer):
    handle = serializers.CharField(max_length=100)
    name = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
    page = serializers.URLField(max_length=500)

    class Meta:
        model = Author
        fields = ("handle", "name", "status", "source_type", "page")


class PictureSerializer(serializers.ModelSerializer):
    thumbnail = serializers.URLField()
    original = serializers.URLField()

    class Meta:
        model = Picture
        fields = ("id", "position", "thumbnail", "original")


class CollectionSerializer(serializers.ModelSerializer):
    author = AuthorSerializer()
    pictures = PictureSerializer(many=True)

    class Meta:
        model = Collection
        fields = ("id", "author", "source", "detail", "pictures", "published_at")

    def create(self, validated_data):
        author_data = validated_data.pop("author")
        pictures_data = validated_data.pop("pictures")
        with transaction.atomic():
            author, _ = Author.objects.get_or_create(
                handle=author_data["handle"],
                defaults={"name": author_data.get("name", ""), "page": author_data["page"]},
            )
            collection = Collection.objects.create(author=author, **validated_data)
            transaction.on_commit(
                partial(create_image_fetching_tasks, collection_id=collection.pk, pictures_data=pictures_data)
            )
        return collection
