from django.core.files.base import ContentFile
from django.db import transaction
from rest_framework import serializers

from pictures.models import Author, Collection, Picture
from pictures.utils import fetch_image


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
    id = serializers.IntegerField()
    author = AuthorSerializer()
    pictures = PictureSerializer(many=True)

    class Meta:
        model = Collection
        fields = ("id", "author", "source", "detail", "pictures", "published_at")

    def create(self, validated_data):
        author_data = validated_data.pop("author")
        pictures_data = validated_data.pop("pictures")
        # Fetch images before opening the database transaction.
        processed_pictures_data = []
        for position, picture_data in enumerate(pictures_data, 1):
            thumbnail = fetch_image(picture_data["thumbnail"])
            original = fetch_image(picture_data["original"])
            processed_pictures_data.append({"position": position, "thumbnail": thumbnail, "original": original})
        with transaction.atomic():
            author, _ = Author.objects.get_or_create(
                handle=author_data["handle"],
                defaults={"name": author_data.get("name", ""), "page": author_data["page"]},
            )
            collection = Collection.objects.create(author=author, **validated_data)
            for picture_data in processed_pictures_data:
                picture = Picture(collection=collection, position=picture_data["position"])
                for field in ("thumbnail", "original"):
                    filename, content = picture_data[field]
                    if isinstance(content, (bytes, bytearray, memoryview)):
                        content = ContentFile(bytes(content), name=filename)
                    getattr(picture, field).save(filename, content, save=False)
                picture.save()
        return collection
