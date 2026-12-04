from django.contrib import admin
from django.db.models import QuerySet
from django.http import HttpRequest
from django.urls import path
from django.utils.html import format_html
from unfold.admin import ModelAdmin

from pictures.filters import HasImageFilter
from pictures.models import Picture
from pictures.tasks import analyze_picture_quality_task
from pictures.views.picture import AddPictureTagAdminView, PictureSlideshowAdminView, RandomPicturesAdminView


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
    def reanalyze_pictures(self, request: HttpRequest, queryset: QuerySet[Picture]):
        for picture_id in queryset.values_list("pk", flat=True).iterator():
            analyze_picture_quality_task.delay(picture_id)

    def get_urls(self):
        opts = Picture._meta
        slideshow_view = self.admin_site.admin_view(PictureSlideshowAdminView.as_view(model_admin=self))
        batch_view = self.admin_site.admin_view(RandomPicturesAdminView.as_view())
        add_tag_view = self.admin_site.admin_view(AddPictureTagAdminView.as_view())
        custom_urls = [
            path("slideshow/", slideshow_view, name=f"{opts.app_label}_{opts.model_name}_slideshow"),
            path("slideshow/batch/", batch_view, name=f"{opts.app_label}_{opts.model_name}_slideshow_batch"),
            path("<int:pk>/tags/", add_tag_view, name=f"{opts.app_label}_{opts.model_name}_add_tag"),
        ]
        return custom_urls + super().get_urls()
