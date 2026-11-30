from urllib.parse import urlencode

from django.contrib import admin
from django.db.models import Count, Max
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from unfold.admin import ModelAdmin, StackedInline, TabularInline

from pictures.filters import HasImageFilter, LatestCollectionFilter, ReviewStatusFilter, UpdatedAtFilter
from pictures.models import Author, Collection, Picture, Tag
from pictures.tasks import analyze_picture_quality_task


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
    readonly_fields = ("page", "created_at", "updated_at")
    exclude = ("handle",)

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


class CollectionPictureInline(StackedInline):
    model = Picture
    extra = 0
    fields = ("original",)
    readonly_fields = ("original",)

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

    # TODO: add preview


@admin.register(Picture)
class PictureAdmin(ModelAdmin):
    list_per_page = 12
    list_display = (
        "id",
        "preview",
        "collection_author",
        "resolution_display",
        "sharpness_display",
        "clipping_display",
        "noise_display",
        "collection_published_at",
    )
    list_filter = (HasImageFilter, "collection__author", "collection__published_at", "tags")
    search_fields = ("id", "collection__author__handle")
    readonly_fields = (
        "preview",
        "width",
        "height",
        "megapixels",
        "resolution_score",
        "sharpness",
        "sharpness_score",
        "shadow_percentage",
        "highlight_percentage",
        "clipping_score",
        "noise",
        "noise_score",
        "median_luminance",
        "luminance_contrast",
        "sha256",
        "phash",
        "analysis_version",
        "analyzed_at",
        "collection",
        "position",
        "original",
    )
    fieldsets = (
        ("Photograph", {"fields": ("collection", "position", "original", "tags")}),
        ("Dimensions", {"fields": ("width", "height", "megapixels", "resolution_score")}),
        ("Sharpness", {"fields": ("sharpness", "sharpness_score")}),
        ("Clipping", {"fields": ("shadow_percentage", "highlight_percentage", "clipping_score")}),
        ("Noise", {"fields": ("noise", "noise_score")}),
        ("Exposure and contrast", {"fields": ("median_luminance", "luminance_contrast")}),
        (
            "Technical information",
            {"classes": ("collapse",), "fields": ("sha256", "phash", "analysis_version", "analyzed_at")},
        ),
    )
    actions = ("reanalyze_pictures",)

    @admin.display(description="author")
    def collection_author(self, obj: Picture):
        return obj.collection.author

    @admin.display(description="published at")
    def collection_published_at(self, obj: Picture):
        return obj.collection.published_at

    @admin.display(description="Preview")
    def preview(self, obj: Picture) -> str:
        if not obj.original:
            return "-"
        return format_html(
            '<img src="{}" style="max-width: 180px; max-height: 80px; object-fit: contain; border-radius: 6px;" />',
            obj.original.url,
        )

    @admin.display(description="Resolution", ordering="resolution_score")
    def resolution_display(self, obj: Picture) -> str:
        return self._score_display(obj.resolution_score)

    @admin.display(description="Sharpness", ordering="sharpness_score")
    def sharpness_display(self, obj: Picture) -> str:
        return self._score_display(obj.sharpness_score)

    @admin.display(description="Clipping", ordering="clipping_score")
    def clipping_display(self, obj: Picture) -> str:
        return self._score_display(obj.clipping_score)

    @admin.display(description="Noise", ordering="noise_score")
    def noise_display(self, obj: Picture) -> str:
        return self._score_display(obj.noise_score)

    @admin.display(description="Analysis")
    def analysis_status(self, obj: Picture) -> str:
        if obj.analysis_version is None:
            return "Pending"
        return f"Analyzed ({obj.analysis_version})"

    @staticmethod
    def _score_display(score: int | None) -> str:
        if score is None:
            return "-"
        return format_html('<progress value="{}" max="100"></progress> {}', score, score)

    @admin.action(description="Reanalyze selected pictures")
    def reanalyze_pictures(self, request, queryset):
        for picture_id in queryset.values_list("pk", flat=True).iterator():
            analyze_picture_quality_task.delay(picture_id)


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
