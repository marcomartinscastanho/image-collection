from urllib.parse import urlencode

from django.conf import settings
from django.contrib import admin
from django.db.models import Count, Max
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from unfold.admin import ModelAdmin, StackedInline, TabularInline

from pictures.filters import HasImageFilter, LatestCollectionFilter, ReviewStatusFilter, UpdatedAtFilter
from pictures.mixins import PicturePreviewMixin
from pictures.models import Author, Collection, Picture, Tag


class CollectionInline(TabularInline):
    model = Collection
    extra = 0
    can_delete = False
    ordering_field = None
    exclude = ("source", "detail")
    readonly_fields = ("pictures", "published_at")
    show_change_link = True

    def pictures(self, obj: Collection):
        if not obj:
            return "-"

        return format_html(
            '<div class="flex flex-row gap-2">{}</div>',
            format_html_join(
                "",
                '<a href="{}" target="_blank"><img src="{}" style="max-height:300px; max-width:300px;" /></a>',
                ((picture.original.url, picture.thumbnail.url) for picture in obj.pictures.all()),
            ),
        )

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Author)
class AuthorAdmin(ModelAdmin):
    inlines = (CollectionInline,)
    list_display = (
        "handle",
        "name",
        "source_type",
        "status",
        "collection_count",
        "latest_collection",
        "created_at",
        "updated_at",
    )
    list_filter = ("source_type", "status", ReviewStatusFilter, LatestCollectionFilter, UpdatedAtFilter)
    list_per_page = 20
    search_fields = ("handle",)
    readonly_fields = ("link", "created_at", "updated_at")
    exclude = ("handle",)

    def link(self, obj: Author = None, *args, **kwargs):
        return format_html(
            '<a href="{}" target="_blank"/>{}</a>', f"{settings.PLATFORM_BASE_URL}/{obj.handle}", obj.name
        )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(_latest_collection=Max("collections__published_at")).annotate(
            _collection_count=Count("collections")
        )

    @admin.display(ordering="_latest_collection", description="Latest collection")
    def latest_collection(self, obj: Author):
        return obj._latest_collection

    @admin.display(ordering="_collection_count", description="Collection count")
    def collection_count(self, obj: Author):
        return obj._collection_count

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        base_url = reverse("admin:pictures_author_changelist")
        searches = [
            {
                "name": "For review",
                "params": {
                    "o": "4.1",
                    "review": "needs_review",
                    "updated": "older_than_1_year",
                    "latest_collection": ">1y",
                },
            },
        ]
        for search in searches:
            search["url"] = f"{base_url}?{urlencode(search['params'])}"
        extra_context["saved_searches"] = searches
        return super().changelist_view(request, extra_context=extra_context)


class CollectionPictureInline(PicturePreviewMixin, StackedInline):
    model = Picture
    extra = 0
    exclude = (
        "position",
        "sha256",
        "phash",
        "resolution_score",
        "sharpness",
        "sharpness_score",
        "shadow_percentage",
        "highlight_percentage",
        "clipping_score",
        "noise",
        "noise_score",
        "tags",
    )

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Collection)
class CollectionAdmin(ModelAdmin):
    list_display = ("id", "author", "num_pictures", "published_at")
    list_filter = ("author",)
    search_fields = ("id",)
    readonly_fields = ("id", "author", "source", "detail", "published_at")
    inlines = (CollectionPictureInline,)

    @admin.display(description="pictures")
    def num_pictures(self, obj: Collection):
        return len(obj.pictures.all())


@admin.register(Picture)
class PictureAdmin(PicturePreviewMixin, ModelAdmin):
    list_per_page = 20
    list_display = (
        "id",
        "collection_author",
        "resolution_score",
        "sharpness_score",
        "clipping_score",
        "noise_score",
        "collection_published_at",
    )
    list_filter = (HasImageFilter, "collection__author", "tags")
    search_fields = ("id",)
    readonly_fields = (
        "collection",
        "position",
        "sha256",
        "phash",
        "resolution_score",
        "sharpness",
        "sharpness_score",
        "shadow_percentage",
        "highlight_percentage",
        "clipping_score",
        "noise",
        "noise_score",
    )

    @admin.display(description="author")
    def collection_author(self, obj: Picture):
        return obj.collection.author

    @admin.display(description="published at")
    def collection_published_at(self, obj: Picture):
        return obj.collection.published_at


class TagPictureInline(TabularInline):
    model = Picture.tags.through
    extra = 0
    can_delete = False
    fields = ("picture_preview",)
    readonly_fields = ("picture_preview",)
    verbose_name = "Picture"
    verbose_name_plural = "Pictures"

    def picture_preview(self, obj):
        picture = obj.picture

        if not picture or not picture.original:
            return "-"

        return format_html(
            '<a href="{}" target="_blank"><img src="{}" style="max-height:200px; max-width:200px;" /></a>',
            picture.original.url,
            picture.thumbnail.url,
        )

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display = ("name", "picture_count")
    search_fields = ("name",)
    inlines = (TagPictureInline,)

    @admin.display(description="Picture count")
    def picture_count(self, obj: Tag):
        return obj.pictures.count()
