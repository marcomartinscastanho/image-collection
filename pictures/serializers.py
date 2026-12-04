from typing import ClassVar

from django.db import transaction
from django.urls import reverse
from rest_framework import serializers

from pictures.models import Author, Collection, Picture
from pictures.services.image_import import create_image_fetching_tasks
from pictures.services.tag_recommendation import recommend_tags
from pictures.validators import HashtagValidator


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ("handle", "name", "status", "source_type", "page")
        read_only_fields = ("status", "source_type")


class RandomPictureCollectionSerializer(serializers.ModelSerializer):
    change_url = serializers.SerializerMethodField()

    class Meta:
        model = Collection
        fields = ("id", "change_url")

    def get_change_url(self, obj: Collection):
        return reverse("admin:pictures_collection_change", args=[obj.pk])


class RandomPictureAuthorSerializer(serializers.ModelSerializer):
    change_url = serializers.SerializerMethodField()

    class Meta:
        model = Author
        fields = ("handle", "change_url")

    def get_change_url(self, obj: Author):
        return reverse("admin:pictures_author_change", args=[obj.pk])


class RandomPictureSerializer(serializers.ModelSerializer):
    author = RandomPictureAuthorSerializer(source="collection.author")
    collection = RandomPictureCollectionSerializer()
    url = serializers.URLField(source="original.url")
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")
    change_url = serializers.SerializerMethodField()
    recommended_tags = serializers.SerializerMethodField()

    class Meta:
        model = Picture
        fields = ("id", "url", "author", "collection", "tags", "change_url", "recommended_tags")
        read_only_fields = ("id", "url", "author", "collection", "tags", "change_url", "recommended_tags")

    def get_change_url(self, obj: Picture):
        return reverse("admin:pictures_picture_change", args=[obj.pk])

    def get_recommended_tags(self, obj: Picture) -> list[str]:
        return [tag.name for tag in recommend_tags(obj, limit=7)]


class PictureSerializer(serializers.ModelSerializer):
    thumbnail = serializers.URLField()
    original = serializers.URLField()

    class Meta:
        model = Picture
        fields = ("id", "position", "thumbnail", "original")
        read_only_fields = ("id",)


class CollectionAuthorSerializer(AuthorSerializer):
    class Meta(AuthorSerializer.Meta):
        extra_kwargs: ClassVar = {
            **getattr(AuthorSerializer.Meta, "extra_kwargs", {}),
            "handle": {"validators": []},
        }


class CollectionSerializer(serializers.ModelSerializer):
    author = CollectionAuthorSerializer()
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
            transaction.on_commit(lambda: create_image_fetching_tasks(collection.pk, pictures_data))
        return collection


class AddTagSerializer(serializers.Serializer):
    picture_id = serializers.IntegerField(read_only=True)
    tag = serializers.CharField(max_length=100, validators=[HashtagValidator])
