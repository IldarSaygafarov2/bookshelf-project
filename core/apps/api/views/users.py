from django.contrib.auth import get_user_model
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from core.apps.api.serializers import users_serializers

User = get_user_model()


@extend_schema_view(
    post=extend_schema(
        tags=["Аутентификация"],
        summary="Регистрация",
        description="Создаёт пользователя. Пароль проверяется стандартными валидаторами Django.",
        responses={201: users_serializers.UserRegistrationSerializer, 400: OpenApiResponse(description="Ошибка в данных")},
    )
)
class UserRegistrationView(generics.CreateAPIView):
    serializer_class = users_serializers.UserRegistrationSerializer
    permission_classes = [AllowAny]


@extend_schema_view(
    post=extend_schema(
        tags=["Аутентификация"],
        summary="Получить JWT-токены",
        description="Принимает `username` и `password`, возвращает `access` и `refresh`.",
    )
)
class TokenObtainView(TokenObtainPairView):
    pass


@extend_schema_view(
    post=extend_schema(
        tags=["Аутентификация"],
        summary="Обновить access-токен",
        description="Принимает `refresh`, возвращает новый `access`.",
    )
)
class TokenRefreshApiView(TokenRefreshView):
    pass


@extend_schema(
    methods=["GET"],
    tags=["Профиль"],
    summary="Получить профиль",
    responses={200: users_serializers.UserSerializer, 401: OpenApiResponse(description="Не авторизован")},
)
@extend_schema(
    methods=["PATCH"],
    tags=["Профиль"],
    summary="Обновить профиль",
    description="Все поля необязательны. Чтобы загрузить аватар, отправьте запрос как `multipart/form-data`.",
    request=users_serializers.UserUpdateSerializer,
    responses={
        200: users_serializers.UserSerializer,
        400: OpenApiResponse(description="Ошибка в данных"),
        401: OpenApiResponse(description="Не авторизован"),
    },
)
@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def get_update_user(request):
    if request.method == "GET":
        serializer = users_serializers.UserSerializer(request.user)
        return Response(serializer.data)
    updated = users_serializers.UserUpdateSerializer(
        request.user, data=request.data, partial=True
    )
    updated.is_valid(raise_exception=True)
    updated = updated.save()
    serializer = users_serializers.UserSerializer(updated)
    return Response(serializer.data)
