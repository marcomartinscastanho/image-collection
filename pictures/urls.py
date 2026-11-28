from django.urls import path
from rest_framework.urlpatterns import format_suffix_patterns

from pictures.views import CollectionsView

urlpatterns = [
    path("collections/", CollectionsView.as_view(), name="collection-list-create"),
]

urlpatterns = format_suffix_patterns(urlpatterns)
