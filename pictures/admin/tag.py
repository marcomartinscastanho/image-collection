from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import ModelAdmin, TabularInline

from pictures.models import Picture, Tag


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
