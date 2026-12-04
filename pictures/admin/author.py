from urllib.parse import urlencode

from django.contrib import admin
from django.db.models import Count, Max
from django.urls import reverse
from django.utils.html import format_html, format_html_join
from unfold.admin import ModelAdmin, TabularInline

from pictures.filters import LatestCollectionFilter, ReviewStatusFilter, UpdatedAtFilter
from pictures.models import Author, Collection


class CollectionInline(TabularInline):
    model = Collection
    extra = 0
    can_delete = False
    ordering_field = None
    fields = ("pictures", "published_at")
    readonly_fields = ("pictures", "published_at")
    show_change_link = True

    def pictures(self, obj: Collection) -> str:
        if not obj:
            return "-"

        return format_html(
            '<div class="flex flex-row gap-1 rounded overflow-hidden">{}</div>',
            format_html_join(
                "",
                '<a href="{}" target="_blank"><img src="{}" style="max-height:300px; max-width:300px;"/></a>',
                (
                    (picture.original.url, picture.thumbnail.url)
                    for picture in obj.pictures.all()
                    if picture.original and picture.thumbnail
                ),
            ),
        )

    def has_add_permission(self, request, obj=None):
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
