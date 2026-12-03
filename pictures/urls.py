from django.urls import path
from rest_framework.urlpatterns import format_suffix_patterns

from pictures.views import CollectionsView
from pictures.views.picture import AddPictureTagAPIView, GetPictureView, RandomPicturesAPIView

urlpatterns = [
    path("collections/", CollectionsView.as_view(), name="collection-list-create"),
    path("random/", RandomPicturesAPIView.as_view(), name="list-random-pictures"),
    path("<int:pk>/", GetPictureView.as_view(), name="get-picture"),
    path("<int:pk>/tags/", AddPictureTagAPIView.as_view(), name="picture-add-tag"),
]

urlpatterns = format_suffix_patterns(urlpatterns)
