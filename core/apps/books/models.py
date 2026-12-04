from django.db import models
from django.templatetags.static import static
from core.apps.common.models import BaseModel
from django.contrib.auth import get_user_model
from django.urls import reverse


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

    def get_avg_rating(self):
        # В API рейтинг считается одним запросом через annotate(avg_rating=...),
        # без annotate — отдельным запросом для одной книги.
        if hasattr(self, 'avg_rating'):
            value = self.avg_rating
        else:
            value = self.reviews.aggregate(avg=models.Avg('rating'))['avg']
        return round(value or 0, 1)

    def get_absolute_url(self):
        return reverse('books:book-detail', kwargs={'slug': self.slug})

    def get_cover(self):
        if not self.cover:
            return static('img/cover-placeholder.svg')
        return self.cover.url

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
            # 0 допустим: после покупки последнего экземпляра остаток становится 0
            models.CheckConstraint(
                name='stock_gte_0',
                condition=models.Q(stock__gte=0)
            )
        ]


class Review(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='reviews', verbose_name='Пользователь')
    book = models.ForeignKey(
        Book, on_delete=models.CASCADE, related_name='reviews', verbose_name='Книга')
    text = models.TextField(verbose_name='Текст')
    rating = models.IntegerField(default=0,  verbose_name='Рейтинг')

    def __str__(self):
        return f'{self.user}: {self.book}: {self.rating}'

    class Meta:
        unique_together = ['user', 'book']
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        constraints = [
            models.CheckConstraint(
                name='rating_gt_0', condition=models.Q(rating__gt=0)
            ),
            models.CheckConstraint(
                name='rating_lte_5', condition=models.Q(rating__lte=5)
            ),
        ]
