from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    phone = models.CharField(max_length=15, verbose_name=_("Номер телефона"))
    avatar = models.ImageField(
        verbose_name=_("Фото пользователя"),
        upload_to="users/avatars/%Y/%m/%d",
        null=True,
        blank=True,
    )

    def get_avatar(self):
        if not self.avatar:
            return "/static/img/avatar-placeholder.svg"
        return self.avatar.url
