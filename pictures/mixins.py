from django.utils.html import format_html

from pictures.models import Picture


class PicturePreviewMixin:
    """
    A mixin to display a clickable picture preview thumbnail in the admin interface.
    Assumes the model has `thumbnail` and `original` fields.
    Automatically adds `picture` to readonly_fields.
    """

    ordering_field = None

    def picture(self, obj: "Picture"):
        if hasattr(obj, "thumbnail") and hasattr(obj, "original") and obj.thumbnail and obj.original:
            return format_html(
                '<a href="{}" target="_blank"><img src="{}" style="max-height: 300px; max-width: 300px;" /></a>',
                obj.original.url,  # Link to original image
                obj.thumbnail.url,  # Display thumbnail
            )
        return None

    picture.short_description = "Picture"

    def get_readonly_fields(self, request, obj: "Picture" = None):
        readonly_fields = list(super().get_readonly_fields(request, obj))
        return ["picture"] + readonly_fields

    def get_exclude(self, request, obj=...):
        exclude = super().get_exclude(request, obj)
        exclude = list(exclude) if exclude else []
        return exclude + ["thumbnail", "original"]
