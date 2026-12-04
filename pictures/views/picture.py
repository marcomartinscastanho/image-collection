from typing import ClassVar

from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.views.generic import TemplateView
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.generics import GenericAPIView, ListAPIView, RetrieveAPIView
from rest_framework.permissions import DjangoModelPermissions, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from unfold.views import UnfoldModelAdminViewMixin

from pictures.models import Picture, Tag
from pictures.serializers import AddTagSerializer, RandomPictureSerializer


class PictureSlideshowAdminView(UnfoldModelAdminViewMixin, TemplateView):  # pragma: no cover
    title = "Picture Slideshow"
    permission_required = ("pictures.view_picture",)
    template_name = "admin/pictures/slideshow.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        app_label = self.model_admin.model._meta.app_label
        model_name = self.model_admin.model._meta.model_name
        admin_namespace = self.model_admin.admin_site.name
        context["batch_url"] = reverse(f"{admin_namespace}:{app_label}_{model_name}_slideshow_batch")
        context["add_tag_url_prefix"] = reverse(
            f"{admin_namespace}:{app_label}_{model_name}_add_tag", kwargs={"pk": 0}
        ).removesuffix("0/tags/")
        return context


class RandomPicturesAdminView(ListAPIView):
    queryset = Picture.objects.select_related("collection__author").prefetch_related("tags").order_by("?")
    serializer_class = RandomPictureSerializer
    authentication_classes = (SessionAuthentication,)
    permission_classes = (IsAuthenticated, DjangoModelPermissions)
    filterset_fields: ClassVar = {"tags__name": ["exact", "iexact"]}


class RandomPicturesAPIView(RandomPicturesAdminView):
    authentication_classes = (JWTAuthentication,)
    permission_classes = (IsAuthenticated,)


class GetPictureAPIView(RetrieveAPIView):
    queryset = Picture.objects.select_related("collection__author").prefetch_related("tags")
    serializer_class = RandomPictureSerializer
    permission_classes = (IsAuthenticated,)


class AddPictureTagAdminView(GenericAPIView):
    queryset = Picture.objects.select_related("collection__author").prefetch_related("tags")
    authentication_classes = (SessionAuthentication,)
    permission_classes = (IsAuthenticated, DjangoModelPermissions)
    serializer_class = AddTagSerializer

    def post(self, request, pk):
        serializer = AddTagSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        picture = get_object_or_404(Picture, pk=pk)
        tag, _ = Tag.objects.get_or_create(name=serializer.validated_data["tag"])
        picture.tags.add(tag)
        return Response({"tag": tag.name, "picture_id": picture.pk}, status=status.HTTP_200_OK)


class AddPictureTagAPIView(AddPictureTagAdminView):
    authentication_classes = (JWTAuthentication,)
    permission_classes = (IsAuthenticated,)
