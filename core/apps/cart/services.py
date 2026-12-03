from django.db import transaction
from django.db.models import F
from django.utils.translation import gettext as _, gettext_lazy

from .models import Cart, Order, OrderItem, OrderDelivery, CartItem
from ..books.models import Book


def get_cart(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    return cart


DELIVERY_PRICES = {"courier": 15_000, "pickup": 0, "post": 25_000}
FREE_COURIER_FROM = 200_000

# Общие варианты для веб-формы оформления (forms.CheckoutForm) и API (OrderCreateSerializer)
DELIVERY_METHOD_CHOICES = [
    ("courier", gettext_lazy("Курьером по Ташкенту")),
    ("pickup", gettext_lazy("Самовывоз")),
    ("post", gettext_lazy("Почтой")),
]
CITY_CHOICES = [
    ("tashkent", gettext_lazy("Ташкент")),
    ("samarkand", gettext_lazy("Самарканд")),
    ("bukhara", gettext_lazy("Бухара")),
    ("namangan", gettext_lazy("Наманган")),
    ("andijan", gettext_lazy("Андижан")),
    ("fergana", gettext_lazy("Фергана")),
    ("nukus", gettext_lazy("Нукус")),
]
PAYMENT_METHOD_CHOICES = [
    ("on_delivery", gettext_lazy("При получении")),
    ("card", gettext_lazy("Картой онлайн")),
]


class OrderError(Exception):
    """Заказ нельзя оформить или отменить"""


def calc_delivery(method, subtotal):
    if method == "courier" and subtotal >= FREE_COURIER_FROM:
        return 0
    return DELIVERY_PRICES[method]


class OutOfStock(Exception):
    pass


@transaction.atomic
def place_order(user, data):
    items = list(
        CartItem.objects.filter(cart__user=user)
        .select_related("book")
        .select_for_update(of=("book",))
    )
    if not items:
        raise OrderError(_("Корзина пуста."))

    for item in items:
        if item.book.stock < item.quantity:
            raise OrderError(
                _("«%(name)s»: в наличии только %(stock)s шт.")
                % {
                    "name": item.book.name,
                    "stock": item.book.stock,
                }
            )

    subtotal = sum(i.book.price * i.quantity for i in items)
    delivery_price = calc_delivery(data["delivery_method"], subtotal)

    order = Order.objects.create(
        user=user,
        payment_method=data["payment_method"],
        total=subtotal + delivery_price,
    )
    OrderDelivery.objects.create(
        order=order,
        price=delivery_price,
        method=data["delivery_method"],
        first_name=data["first_name"],
        last_name=data["last_name"],
        phone=data["phone"],
        email=data["email"],
        city=data["city"],
        address=data.get("address", ""),
        comment=data.get("comment", ""),
    )
    OrderItem.objects.bulk_create(
        [
            OrderItem(
                order=order,
                book=i.book,
                title=i.book.name,
                price=i.book.price,
                quantity=i.quantity,
            )
            for i in items
        ]
    )
    for i in items:
        Book.objects.filter(pk=i.book_id).update(stock=F("stock") - i.quantity)

    CartItem.objects.filter(cart__user=user).delete()
    return order


@transaction.atomic
def cancel_order(order):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status == Order.Status.CANCELLED:
        return order
    if order.status in (Order.Status.SHIPPED, Order.Status.DELIVERED):
        raise OrderError(_("Заказ уже отправлен, отменить его нельзя."))

    for item in order.order_items.exclude(book=None):
        Book.objects.filter(pk=item.book_id).update(stock=F("stock") + item.quantity)

    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status"])
    return order
