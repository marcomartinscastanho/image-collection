from django.contrib import admin
from unfold.admin import ModelAdmin, StackedInline

from pictures.models import Collection, Picture


class CollectionPictureInline(StackedInline):
    model = Picture
    extra = 0
    fields = ("original",)
    readonly_fields = ("original",)
    show_change_link = True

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
