from rest_framework.generics import ListCreateAPIView
from rest_framework.permissions import IsAuthenticated

from pictures.models import Collection
from pictures.serializers import CollectionSerializer


class CollectionsAPIView(ListCreateAPIView):
    queryset = Collection.objects.select_related("author").prefetch_related("pictures")
    serializer_class = CollectionSerializer
    permission_classes = (IsAuthenticated,)
