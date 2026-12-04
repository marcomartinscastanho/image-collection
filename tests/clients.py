from django.contrib.auth import get_user_model
from django.contrib.auth.models import AbstractBaseUser
from rest_framework.response import Response
from rest_framework.test import APIClient as DRFAPICLient


class APIClient(DRFAPICLient):
    def authenticate(self, user: AbstractBaseUser | None = None) -> AbstractBaseUser:
        if user is None:
            User = get_user_model()
            user = User.objects.create_user(username="testuser", password="testpassword")
        self.force_authenticate(user=user)
        return user

    def get(self, path, data=None, follow=False, **extra) -> Response:
        return super().get(path, data, follow, **extra)

    def post(self, path, data=None, format=None, content_type=None, follow=False, **extra) -> Response:
        return super().post(path, data, format, content_type, follow, **extra)
