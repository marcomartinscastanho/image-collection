from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin, StackedInline

from pictures.models import Picture, Tag


class TagPictureInline(StackedInline):
    model = Picture.tags.through
    extra = 0
    can_delete = False
    fields = ("picture", "original")
    readonly_fields = ("picture", "original")
    verbose_name = "Picture"
    verbose_name_plural = "Pictures"

    @admin.display(description="Picture")
    def original(self, obj):
        if not obj.picture.original:
            return "—"
        return format_html('<img src="{}" style="max-height:300px; max-width:300px;" />', obj.picture.original.url)

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Tag)
class TagAdmin(ModelAdmin):
    list_display = ("name", "picture_count")
    search_fields = ("name",)
    inlines = (TagPictureInline,)

    @admin.display(description="Picture count")
    def picture_count(self, obj: Tag):
        return obj.pictures.count()
