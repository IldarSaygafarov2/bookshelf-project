from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import render, get_object_or_404, redirect

from core.apps.books.models import Book
from .forms import QuantityForm, CheckoutForm
from .models import CartItem, Order
from .services import get_cart, place_order, OrderError, calc_delivery, cancel_order


@login_required(login_url='users:login-page')
def add_to_cart(request, book_id):
    book = get_object_or_404(Book, pk=book_id)
    cart = get_cart(request)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, book=book)
    if not created:
        cart_item.quantity = F("quantity") + 1
        cart_item.save(update_fields=["quantity"])
    messages.success(request, 'Товар добавлен в корзину')
    return redirect("cart:cart-page")


@login_required(login_url='users:login-page')
def show_cart_page(request):
    cart = get_cart(request)
    cart_items = cart.cart_items.select_related('book')
    context = {
        'cart_items': cart_items
    }
    return render(request, 'cart/cart.html', context)


@login_required(login_url='users:login-page')
def update_cart(request, cart_item_id):
    cart_item = get_object_or_404(
        CartItem.objects.select_related('book'),
        pk=cart_item_id,
        cart__user=request.user
    )
    form = QuantityForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Произошла ошибка при добавлении в корзину!')
        return redirect('cart:cart-page')

    quantity = form.cleaned_data['quantity']
    if quantity < 0:
        messages.error(request, 'Нельзя добавить отрицательное количество')
        return redirect('cart:cart-page')

    if quantity == 0:
        cart_item.delete()
        messages.success(request, 'Товар удален из корзины')
        return redirect('cart:cart-page')
    elif quantity > cart_item.book.stock:
        messages.error(request, 'Товара не осталось на складе')
    else:
        cart_item.quantity = quantity
        cart_item.save(update_fields=['quantity'])
        messages.success(request, 'Корзина обновлена')
    return redirect('cart:cart-page')


@login_required(login_url='users:login-page')
def clear_cart(request):
    cart_items = CartItem.objects.filter(cart__user=request.user)
    cart_items.delete()
    messages.success(request, 'Корзина очищена')
    return redirect('cart:cart-page')


@login_required(login_url='users:login-page')
def show_checkout_page(request):
    cart_items = list(CartItem.objects.filter(cart__user=request.user).select_related('book'))
    if not cart_items:
        messages.info(request, 'Корзина пуста. Нужно добавить товары')
        return redirect('cart:cart-page')

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                order = place_order(request.user, form.cleaned_data)
            except OrderError as e:
                messages.error(request, str(e))
                return redirect('cart:cart-page')
            messages.success(request, f'Заказ №{order.pk} Оформлен!')
            return redirect('users:profile-page')
    else:
        user = request.user
        form = CheckoutForm(initial={
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'phone': getattr(user, 'phone', '')
        })

    subtotal = sum(i.get_total_price for i in cart_items)
    delivery_method = form['delivery_method'].value() or 'courier'
    delivery_cost = calc_delivery(delivery_method, subtotal)

    context = {
        'form': form,
        'cart_items': cart_items,
        'subtotal': subtotal,
        'delivery_cost': delivery_cost,
        'total': subtotal + delivery_cost,
    }
    return render(request, 'cart/checkout.html', context)


@login_required
def order_cancel(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if order.status != Order.Status.NEW:
        messages.error(request, "Отменить можно только новый заказ.")
        return redirect("users:profile-page")
    try:
        cancel_order(order)
    except OrderError as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"Заказ №{order.pk} отменён.")
    return redirect("users:profile-page")
