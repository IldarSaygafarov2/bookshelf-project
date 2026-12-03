from django.db.models import F
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from core.apps.api.serializers import cart as cart_serializers
from core.apps.cart import services as cart_services
from core.apps.cart.models import Cart, CartItem, Order

ORDER_QUERYSET = Order.objects.select_related("order_delivery").prefetch_related("order_items")

VALIDATION_ERROR = OpenApiResponse(description="Ошибка валидации — текст ошибки по полям или в `detail`")
NOT_FOUND = OpenApiResponse(description="Не найдено (или принадлежит другому пользователю)")


def _cart_data(request):
    cart = cart_services.get_cart(request)
    cart = Cart.objects.prefetch_related("cart_items__book").get(pk=cart.pk)
    return cart_serializers.CartSerializer(cart).data


def _order_data(order_id):
    return cart_serializers.OrderSerializer(ORDER_QUERYSET.get(pk=order_id)).data


# ---------- Корзина ----------


@extend_schema(
    tags=["Корзина"],
    summary="Получить корзину",
    description="Возвращает корзину текущего пользователя. Если корзины ещё нет — она создаётся пустой.",
    responses={200: cart_serializers.CartSerializer},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_user_cart(request):
    return Response(_cart_data(request))


@extend_schema(
    tags=["Корзина"],
    summary="Добавить книгу в корзину",
    description=(
        "Если книга уже в корзине, количество **увеличивается** на `quantity`. "
        "Общее количество в корзине не может превышать остаток на складе."
    ),
    request=cart_serializers.CartItemCreateSerializer,
    responses={201: cart_serializers.CartSerializer, 400: VALIDATION_ERROR},
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def add_to_cart(request):
    cart = cart_services.get_cart(request)
    serializer = cart_serializers.CartItemCreateSerializer(data=request.data, context={"cart": cart})
    serializer.is_valid(raise_exception=True)

    book, quantity = serializer.validated_data["book"], serializer.validated_data["quantity"]
    item, created = CartItem.objects.get_or_create(cart=cart, book=book, defaults={"quantity": quantity})
    if not created:
        item.quantity = F("quantity") + quantity
        item.save(update_fields=["quantity"])
    return Response(_cart_data(request), status=status.HTTP_201_CREATED)


@extend_schema(
    methods=["PATCH"],
    tags=["Корзина"],
    summary="Изменить количество",
    description="Устанавливает новое количество книги в корзине (не прибавляет). Для удаления используйте DELETE.",
    request=cart_serializers.CartItemUpdateSerializer,
    responses={200: cart_serializers.CartSerializer, 400: VALIDATION_ERROR, 404: NOT_FOUND},
)
@extend_schema(
    methods=["DELETE"],
    tags=["Корзина"],
    summary="Удалить книгу из корзины",
    responses={204: None, 404: NOT_FOUND},
)
@api_view(["DELETE", "PATCH"])
@permission_classes([IsAuthenticated])
def update_delete_cart_item(request, cart_item_id):
    item = get_object_or_404(
        CartItem.objects.select_related("book"), pk=cart_item_id, cart__user=request.user,
    )
    if request.method == "DELETE":
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = cart_serializers.CartItemUpdateSerializer(item, data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(_cart_data(request))


# ---------- Заказы ----------


@extend_schema(
    methods=["GET"],
    tags=["Заказы"],
    summary="Мои заказы",
    description="Список заказов текущего пользователя, новые сверху.",
    responses={200: cart_serializers.OrderSerializer(many=True)},
)
@extend_schema(
    methods=["POST"],
    tags=["Заказы"],
    summary="Оформить заказ",
    description=(
        "Создаёт заказ из текущей корзины: фиксирует названия и цены книг, списывает остатки "
        "со склада и очищает корзину. Всё выполняется в одной транзакции.\n\n"
        "Доставка: курьер — 15 000 (бесплатно от 200 000), самовывоз — 0, почта — 25 000."
    ),
    request=cart_serializers.OrderCreateSerializer,
    responses={
        201: cart_serializers.OrderSerializer,
        400: OpenApiResponse(description="Ошибка в данных, корзина пуста или книг не хватает на складе"),
    },
)
@api_view(["POST", "GET"])
@permission_classes([IsAuthenticated])
def get_create_orders(request):
    if request.method == "GET":
        orders = ORDER_QUERYSET.filter(user=request.user).order_by("-created_at")
        return Response(cart_serializers.OrderSerializer(orders, many=True).data)

    serializer = cart_serializers.OrderCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        order = cart_services.place_order(request.user, serializer.validated_data)
    except cart_services.OrderError as e:
        return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(_order_data(order.pk), status=status.HTTP_201_CREATED)


@extend_schema(
    tags=["Заказы"],
    summary="Детали заказа",
    description="Пользователь видит только свои заказы, администратор — любые.",
    responses={200: cart_serializers.OrderSerializer, 404: NOT_FOUND},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_order_detail(request, order_id):
    orders = ORDER_QUERYSET if request.user.is_staff else ORDER_QUERYSET.filter(user=request.user)
    order = get_object_or_404(orders, pk=order_id)
    return Response(cart_serializers.OrderSerializer(order).data)


@extend_schema(
    tags=["Заказы"],
    summary="Отменить заказ",
    description="Пользователь может отменить только свой заказ в статусе `new`. Книги возвращаются на склад.",
    request=None,
    responses={
        200: cart_serializers.OrderSerializer,
        400: OpenApiResponse(description="Заказ уже нельзя отменить"),
        404: NOT_FOUND,
    },
)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def cancel_order(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    if order.status != Order.Status.NEW:
        return Response({"detail": "Отменить можно только новый заказ."}, status=status.HTTP_400_BAD_REQUEST)
    cart_services.cancel_order(order)
    return Response(_order_data(order.pk))


@extend_schema(
    tags=["Заказы"],
    summary="Изменить статус заказа (админ)",
    description=(
        "Только для администраторов (`is_staff`). При переводе в `cancelled` книги возвращаются на склад. "
        "Отменённый заказ изменить нельзя."
    ),
    request=cart_serializers.OrderStatusSerializer,
    responses={
        200: cart_serializers.OrderSerializer,
        400: VALIDATION_ERROR,
        403: OpenApiResponse(description="Нет прав администратора"),
        404: NOT_FOUND,
    },
)
@api_view(["PATCH"])
@permission_classes([IsAdminUser])
def update_order_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    serializer = cart_serializers.OrderStatusSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    new_status = serializer.validated_data["status"]

    if order.status == Order.Status.CANCELLED:
        return Response({"detail": "Отменённый заказ изменить нельзя."}, status=status.HTTP_400_BAD_REQUEST)

    if new_status == Order.Status.CANCELLED:
        try:
            cart_services.cancel_order(order)
        except cart_services.OrderError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    else:
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])
    return Response(_order_data(order.pk))
