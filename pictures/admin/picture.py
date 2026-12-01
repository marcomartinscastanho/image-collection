import random

from django.contrib import admin
from django.core.cache import cache
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponseForbidden, JsonResponse
from django.urls import path, reverse
from django.utils.html import format_html
from django.views.generic import TemplateView
from unfold.admin import ModelAdmin
from unfold.views import UnfoldModelAdminViewMixin

from pictures.filters import HasImageFilter
from pictures.models import Picture
from pictures.tasks import analyze_picture_quality_task

BATCH_SIZE = 30
CACHE_TIMEOUT = 30 * 60


def get_shuffled_picture_ids():
    """
    Return a cached, shuffled list of picture IDs.
    The list is shared between slideshow visitors.
    """
    cache_key = "pictures:slideshow:shuffled_ids:v1"
    picture_ids = cache.get(cache_key)
    if picture_ids is None:
        picture_ids = list(Picture.objects.exclude(original="").values_list("pk", flat=True))
        random.shuffle(picture_ids)
        cache.set(cache_key, picture_ids, CACHE_TIMEOUT)
    return picture_ids


class PictureSlideshowView(UnfoldModelAdminViewMixin, TemplateView):
    title = "Picture Slideshow"
    permission_required = ("pictures.view_picture",)
    template_name = "admin/pictures/slideshow.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        app_label = self.model_admin.model._meta.app_label
        model_name = self.model_admin.model._meta.model_name
        admin_namespace = self.model_admin.admin_site.name
        context["batch_url"] = reverse(f"{admin_namespace}:{app_label}_{model_name}_slideshow_batch")
        return context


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
        slideshow_view = self.admin_site.admin_view(PictureSlideshowView.as_view(model_admin=self))
        batch_view = self.admin_site.admin_view(self.slideshow_batch_view)
        custom_urls = [
            path("slideshow/", slideshow_view, name=f"{opts.app_label}_{opts.model_name}_slideshow"),
            path("slideshow/batch/", batch_view, name=f"{opts.app_label}_{opts.model_name}_slideshow_batch"),
        ]
        return custom_urls + super().get_urls()

    def slideshow_batch_view(self, request: HttpRequest):
        if not request.user.has_perm(f"{Picture._meta.app_label}.view_{Picture._meta.model_name}"):
            return HttpResponseForbidden()
        picture_ids = get_shuffled_picture_ids()
        if not picture_ids:
            return JsonResponse({"pictures": [], "next_cursor": None, "total": 0})
        cursor = request.GET.get("cursor")
        if cursor is None:
            start = random.randrange(len(picture_ids))
        else:
            try:
                start = int(cursor) % len(picture_ids)
            except ValueError:
                return JsonResponse({"error": "Invalid cursor"}, status=400)
        batch_ids = [picture_ids[(start + i) % len(picture_ids)] for i in range(min(BATCH_SIZE, len(picture_ids)))]
        found = Picture.objects.filter(pk__in=batch_ids).exclude(original="").in_bulk()
        pictures = [{"id": pk, "url": found[pk].original.url} for pk in batch_ids if pk in found]
        return JsonResponse(
            {
                "pictures": pictures,
                "next_cursor": (start + len(batch_ids)) % len(picture_ids),
                "total": len(picture_ids),
            }
        )
