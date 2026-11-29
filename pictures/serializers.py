from django.db import transaction
from rest_framework import serializers

from pictures.models import Author, Collection, Picture
from pictures.tasks import create_picture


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
        for position, picture_data in enumerate(pictures_data, 1):
            create_picture.delay(
                collection_id=collection.pk,
                position=position,
                thumbnail_url=picture_data["thumbnail"],
                original_url=picture_data["original"],
            )
        return collection
