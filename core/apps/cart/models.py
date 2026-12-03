from django.contrib.auth import get_user_model
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.apps.books.models import Book
from core.apps.common.models import BaseModel

User = get_user_model()


class Cart(BaseModel):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="cart",
        verbose_name="Пользователь",
    )

    def __str__(self) -> str:
        return f"Корзина пользователя: {self.user}"

    @property
    def total_price(self):
        cart_items = self.cart_items.all()
        return sum([item.get_total_price for item in cart_items])

    class Meta:
        verbose_name = "Корзина пользователя"
        verbose_name_plural = "Корзины пользователей"


class CartItem(BaseModel):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="cart_items",
        verbose_name="Корзина",
    )
    book = models.ForeignKey(Book, on_delete=models.CASCADE, verbose_name="Книга")
    quantity = models.PositiveSmallIntegerField(verbose_name="Кол-во", default=1)

    @property
    def get_total_price(self):
        return self.quantity * self.book.price

    def __str__(self) -> str:
        return f"{self.cart}: {self.book}: {self.quantity}"

    class Meta:
        verbose_name = "Товар в корзине"
        verbose_name_plural = "Товары в корзине"
        constraints = [
            models.CheckConstraint(
                name="quantity_gt_0",
                condition=models.Q(quantity__gt=0),
            )
        ]


class Order(BaseModel):
    class Status(models.TextChoices):
        NEW = "new", _("Новый")
        PAID = "paid", _("Оплачен")
        SHIPPED = "shipped", _("Отправлен")
        DELIVERED = "delivered", _("Доставлен")
        CANCELLED = "cancelled", _("Отменен")

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="Пользователь",
    )
    status = models.CharField(
        verbose_name="Статус", choices=Status.choices, max_length=20, default=Status.NEW
    )
    payment_method = models.CharField(verbose_name="Способ оплаты", max_length=30)
    total = models.PositiveIntegerField(verbose_name="Общая сумма")

    def __str__(self) -> str:
        return f"{self.user}: {self.status}: {self.total}"

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"


class OrderItem(BaseModel):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        verbose_name="Заказ",
        related_name="order_items",
    )
    book = models.ForeignKey(
        Book, on_delete=models.SET_NULL, null=True, verbose_name="Книга"
    )
    quantity = models.PositiveSmallIntegerField(verbose_name="Кол-во")
    title = models.CharField(max_length=255, null=True)
    price = models.DecimalField(verbose_name="Цена", decimal_places=2, max_digits=20)

    def __str__(self) -> str:
        return f"{self.book}: {self.quantity}: {self.price}"

    class Meta:
        unique_together = ("order", "book")
        verbose_name = "Товар в заказе"
        verbose_name_plural = "Товары в заказе"


class OrderDelivery(BaseModel):
    order = models.OneToOneField(
        Order,
        on_delete=models.CASCADE,
        verbose_name="Заказ",
        related_name="order_delivery",
    )
    first_name = models.CharField(verbose_name="Имя", max_length=50)
    last_name = models.CharField(verbose_name="Фамилия", max_length=60)
    phone = models.CharField(verbose_name="Номер телефона", max_length=15)
    email = models.EmailField(verbose_name="Почта")
    method = models.CharField(max_length=20, verbose_name="Способ доставки")
    city = models.CharField(verbose_name="Город", max_length=50)
    address = models.CharField(verbose_name="Адрес", max_length=100)
    comment = models.TextField(verbose_name="Комментарий", null=True)
    price = models.PositiveIntegerField(default=0, verbose_name="Стоимость доставки")

    class Meta:
        verbose_name = "Инфо доставки"
        verbose_name_plural = "Инфо доставок"
