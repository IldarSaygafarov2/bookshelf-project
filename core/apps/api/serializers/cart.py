from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from core.apps.books.models import Book
from core.apps.cart.models import Cart, CartItem, Order, OrderDelivery, OrderItem
from core.apps.cart.services import CITY_CHOICES, DELIVERY_METHOD_CHOICES, PAYMENT_METHOD_CHOICES


# ---------- Корзина ----------


class CartBookSerializer(serializers.ModelSerializer):
    cover = serializers.CharField(source="get_cover", read_only=True)

    class Meta:
        model = Book
        fields = ["id", "name", "slug", "author", "price", "stock", "cover"]


class CartItemSerializer(serializers.ModelSerializer):
    book = CartBookSerializer(read_only=True)
    total_price = serializers.DecimalField(
        source="get_total_price", max_digits=14, decimal_places=3, read_only=True,
        help_text="Цена книги × количество",
    )

    class Meta:
        model = CartItem
        fields = ["id", "book", "quantity", "total_price"]


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(source="cart_items", many=True, read_only=True)
    items_count = serializers.SerializerMethodField(help_text="Сколько экземпляров книг в корзине")
    total_price = serializers.DecimalField(
        max_digits=14, decimal_places=3, read_only=True, help_text="Сумма всех товаров без доставки",
    )

    class Meta:
        model = Cart
        fields = ["id", "items", "items_count", "total_price", "updated_at"]

    @extend_schema_field(serializers.IntegerField())
    def get_items_count(self, obj) -> int:
        # cart_items подгружены через prefetch_related — лишних запросов нет
        return sum(item.quantity for item in obj.cart_items.all())


class CartItemCreateSerializer(serializers.Serializer):
    """Добавление книги в корзину. В context нужно передать `cart`."""

    book = serializers.PrimaryKeyRelatedField(
        queryset=Book.objects.filter(is_active=True), help_text="id книги",
    )
    quantity = serializers.IntegerField(min_value=1, default=1, help_text="Сколько добавить")

    def validate(self, attrs):
        book, quantity = attrs["book"], attrs["quantity"]
        in_cart = (
            CartItem.objects.filter(cart=self.context["cart"], book=book)
            .values_list("quantity", flat=True)
            .first()
        ) or 0
        if in_cart + quantity > book.stock:
            raise serializers.ValidationError(
                {"quantity": f"В наличии только {book.stock} шт., в корзине уже {in_cart} шт."}
            )
        return attrs


class CartItemUpdateSerializer(serializers.ModelSerializer):
    quantity = serializers.IntegerField(min_value=1, help_text="Новое количество (не прибавка)")

    class Meta:
        model = CartItem
        fields = ["quantity"]

    def validate_quantity(self, value):
        stock = self.instance.book.stock
        if value > stock:
            raise serializers.ValidationError(f"В наличии только {stock} шт.")
        return value


# ---------- Заказы ----------


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["id", "book", "title", "price", "quantity"]
        extra_kwargs = {
            "book": {"help_text": "id книги; null, если книгу удалили из каталога"},
            "title": {"help_text": "Название на момент покупки"},
            "price": {"help_text": "Цена за штуку на момент покупки"},
        }


class OrderDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderDelivery
        fields = [
            "first_name", "last_name", "phone", "email",
            "method", "city", "address", "comment", "price",
        ]


class OrderSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    items = OrderItemSerializer(source="order_items", many=True, read_only=True)
    delivery = OrderDeliverySerializer(source="order_delivery", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id", "status", "status_display", "payment_method",
            "total", "items", "delivery", "created_at",
        ]
        extra_kwargs = {"total": {"help_text": "Товары + доставка"}}


class OrderCreateSerializer(serializers.Serializer):
    """Данные оформления заказа. Товары берутся из корзины пользователя."""

    first_name = serializers.CharField(max_length=50)
    last_name = serializers.CharField(max_length=60)
    phone = serializers.CharField(max_length=15)
    email = serializers.EmailField()
    delivery_method = serializers.ChoiceField(choices=DELIVERY_METHOD_CHOICES)
    city = serializers.ChoiceField(choices=CITY_CHOICES)
    address = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default="",
        help_text="Обязателен для доставки курьером и почтой",
    )
    comment = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    payment_method = serializers.ChoiceField(choices=PAYMENT_METHOD_CHOICES)

    def validate(self, attrs):
        if attrs["delivery_method"] != "pickup" and not attrs.get("address"):
            raise serializers.ValidationError({"address": "Укажите адрес доставки."})
        return attrs


class OrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.Status.choices)
