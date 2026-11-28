from datetime import timedelta

from django.contrib import admin
from django.db.models import Max, Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from pictures.models import Author


class ReviewStatusFilter(admin.SimpleListFilter):
    title = _("Review status")
    parameter_name = "review"

    def lookups(self, request, model_admin):
        return [
            ("needs_review", _("Needs review")),
        ]

    def queryset(self, request, queryset):
        if self.value() == "needs_review":
            return queryset.exclude(status__in=[Author.Status.DISCONTINUED, Author.Status.STALE])
        return queryset


class LatestCollectionFilter(admin.SimpleListFilter):
    title = "latest collection"
    parameter_name = "latest_collection"

    def lookups(self, request, model_admin):
        return (
            ("7", "Last 7 days"),
            ("30", "Last 30 days"),
            ("1y", "Last 1 year"),
            (">1y", "Over 1 year ago"),
            ("none", "No collections"),
        )

    def queryset(self, request, queryset):
        queryset = queryset.annotate(_latest_collection=Max("collections__published_at"))
        value = self.value()
        if value == "7":
            return queryset.filter(_latest_collection__gte=timezone.now() - timedelta(days=7))
        if value == "30":
            return queryset.filter(_latest_collection__gte=timezone.now() - timedelta(days=30))
        if value == "1y":
            return queryset.filter(_latest_collection__gte=timezone.now() - timedelta(days=365))
        if value == ">1y":
            return queryset.filter(_latest_collection__lt=timezone.now() - timedelta(days=365))
        if value == "none":
            return queryset.filter(_latest_collection__isnull=True)
        return queryset


class UpdatedAtFilter(admin.SimpleListFilter):
    title = _("updated_at")
    parameter_name = "updated"

    def lookups(self, request, model_admin):
        return (
            ("today", _("Today")),
            ("past_7_days", _("Past 7 days")),
            ("this_month", _("This month")),
            ("this_year", _("This year")),
            ("older_than_1_year", _("Older than 1 year")),
        )

    def queryset(self, request, queryset):
        value = self.value()
        now = timezone.now()

        if value == "today":
            return queryset.filter(updated_at__date=now.date())
        if value == "past_7_days":
            return queryset.filter(updated_at__gte=now - timedelta(days=7))
        if value == "this_month":
            return queryset.filter(updated_at__year=now.year, updated_at__month=now.month)
        if value == "this_year":
            return queryset.filter(updated_at__year=now.year)
        if value == "older_than_1_year":
            return queryset.filter(updated_at__lt=now - timedelta(days=365))
        return queryset


class HasImageFilter(admin.SimpleListFilter):
    title = "has image"
    parameter_name = "has_image"

    def lookups(self, request, model_admin):
        return (("True", True), ("False", False))

    def queryset(self, request, queryset):
        if self.value() == "True":
            return queryset.filter(~Q(thumbnail="") & ~Q(original=""))
        elif self.value() == "False":
            return queryset.filter(
                Q(thumbnail="") | Q(original="") | Q(thumbnail__isnull=True) | Q(original__isnull=True)
            )
