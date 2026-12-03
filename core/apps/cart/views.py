from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from core.apps.books.models import Book
from .forms import CheckoutForm, QuantityForm
from .models import CartItem, Order
from .services import (
    DELIVERY_METHOD_CHOICES,
    FREE_COURIER_FROM,
    OrderError,
    calc_delivery,
    cancel_order,
    get_cart,
    place_order,
)


@require_POST
@login_required(login_url="users:login-page")
def add_to_cart(request, book_id):
    book = get_object_or_404(Book, pk=book_id, is_active=True)
    cart = get_cart(request)
    in_cart = (
        CartItem.objects.filter(cart=cart, book=book)
        .values_list("quantity", flat=True)
        .first()
        or 0
    )
    if in_cart + 1 > book.stock:
        messages.error(
            request,
            _("Больше нет в наличии: осталось %(stock)s шт.") % {"stock": book.stock},
        )
        return redirect(book.get_absolute_url())

    cart_item, created = CartItem.objects.get_or_create(cart=cart, book=book)
    if not created:
        cart_item.quantity = F("quantity") + 1
        cart_item.save(update_fields=["quantity"])
    messages.success(request, _("«%(name)s» добавлена в корзину") % {"name": book.name})
    return redirect("cart:cart-page")


@login_required(login_url="users:login-page")
def show_cart_page(request):
    cart_items = list(
        CartItem.objects.filter(cart__user=request.user).select_related("book")
    )
    subtotal = sum(item.get_total_price for item in cart_items)
    context = {
        "cart_items": cart_items,
        "units": sum(item.quantity for item in cart_items),
        "subtotal": subtotal,
        "free_delivery": subtotal >= FREE_COURIER_FROM,
        "free_delivery_from": FREE_COURIER_FROM,
    }
    return render(request, "cart/cart.html", context)


@require_POST
@login_required(login_url="users:login-page")
def update_cart(request, cart_item_id):
    cart_item = get_object_or_404(
        CartItem.objects.select_related("book"),
        pk=cart_item_id,
        cart__user=request.user,
    )
    form = QuantityForm(request.POST)
    if not form.is_valid():
        messages.error(request, _("Некорректное количество"))
        return redirect("cart:cart-page")

    quantity = form.cleaned_data["quantity"]
    if quantity == 0:
        cart_item.delete()
        messages.success(request, _("Товар удалён из корзины"))
    elif quantity > cart_item.book.stock:
        messages.error(
            request,
            _("«%(name)s»: в наличии только %(stock)s шт.")
            % {
                "name": cart_item.book.name,
                "stock": cart_item.book.stock,
            },
        )
    else:
        cart_item.quantity = quantity
        cart_item.save(update_fields=["quantity"])
    return redirect("cart:cart-page")


@require_POST
@login_required(login_url="users:login-page")
def clear_cart(request):
    CartItem.objects.filter(cart__user=request.user).delete()
    messages.success(request, _("Корзина очищена"))
    return redirect("cart:cart-page")


@login_required(login_url="users:login-page")
def show_checkout_page(request):
    cart_items = list(
        CartItem.objects.filter(cart__user=request.user).select_related("book")
    )
    if not cart_items:
        messages.info(request, _("Корзина пуста. Нужно добавить товары"))
        return redirect("cart:cart-page")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                order = place_order(request.user, form.cleaned_data)
            except OrderError as e:
                messages.error(request, str(e))
                return redirect("cart:cart-page")
            messages.success(request, _("Заказ №%(id)s оформлен!") % {"id": order.pk})
            return redirect("users:profile-page")
    else:
        user = request.user
        form = CheckoutForm(
            initial={
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone": user.phone,
            }
        )

    subtotal = sum(i.get_total_price for i in cart_items)
    delivery_method = form["delivery_method"].value() or "courier"
    delivery_options = [
        {
            "value": method,
            "label": label,
            "price": calc_delivery(method, subtotal),
            "checked": method == delivery_method,
        }
        for method, label in DELIVERY_METHOD_CHOICES
    ]
    delivery_cost = next(
        (o["price"] for o in delivery_options if o["checked"]),
        delivery_options[0]["price"],
    )

    context = {
        "form": form,
        "cart_items": cart_items,
        "units": sum(i.quantity for i in cart_items),
        "subtotal": subtotal,
        "delivery_options": delivery_options,
        "delivery_cost": delivery_cost,
        "total": subtotal + delivery_cost,
    }
    return render(request, "cart/checkout.html", context)


@require_POST
@login_required(login_url="users:login-page")
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if order.status != Order.Status.NEW:
        messages.error(request, _("Отменить можно только новый заказ."))
        return redirect("users:profile-page")
    try:
        cancel_order(order)
    except OrderError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, _("Заказ №%(id)s отменён.") % {"id": order.pk})
    return redirect("users:profile-page")
