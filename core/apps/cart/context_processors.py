from django.db.models import Sum

from .models import CartItem


def get_cart_total(request):
    if not request.user.is_authenticated:
        return {"cart_total": 0}
    count = CartItem.objects.filter(cart__user=request.user).aggregate(n=Sum('quantity'))['n']
    return {"cart_total": count or 0}
