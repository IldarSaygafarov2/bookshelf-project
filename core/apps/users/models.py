from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    phone = models.CharField(max_length=15, unique=True,
                             verbose_name='Номер телефона')
    avatar = models.ImageField(
        verbose_name='Фото пользователя', upload_to='users/avatars/%Y/%m/%d', null=True, blank=True)

    def get_avatar(self):
        if not self.avatar:
            return '/static/img/avatar-placeholder.svg'
        return self.avatar.url
