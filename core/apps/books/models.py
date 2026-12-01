from django.db import models
from core.apps.common.models import BaseModel
from django.contrib.auth import get_user_model


User = get_user_model()


class Category(BaseModel):
    name = models.CharField(verbose_name='Название',
                            max_length=100, unique=True)
    slug = models.SlugField(verbose_name='Слаг', max_length=120, unique=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'


class Book(BaseModel):
    name = models.CharField(verbose_name='Название',
                            max_length=150, unique=True)
    slug = models.SlugField(verbose_name='Слаг', max_length=170, unique=True)
    author = models.CharField(verbose_name='Автор', max_length=100, null=True)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name='books', verbose_name='Категория')
    description = models.TextField(verbose_name='Описание')
    price = models.DecimalField(
        max_digits=9, decimal_places=3, verbose_name='Стоимость')
    stock = models.PositiveSmallIntegerField(verbose_name='Кол-во')
    cover = models.ImageField(verbose_name='Обложка',
                              upload_to='books/covers/', null=True, blank=True)
    is_active = models.BooleanField(verbose_name='Активна?', default=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Книга'
        verbose_name_plural = 'Книги'
        constraints = [
            models.CheckConstraint(
                name='price_gt_0',
                condition=models.Q(price__gt=0)
            ),
            models.CheckConstraint(
                name='stock_gt_0',
                condition=models.Q(stock__gt=0)
            )
        ]
