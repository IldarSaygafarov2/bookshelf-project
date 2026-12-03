from django.db.models import Avg, Count, FloatField, Q, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from core.apps.api.pagination import BookPagination
from core.apps.api.permissions import IsReviewOwner
from core.apps.api.serializers import books as books_serializer
from core.apps.books.models import Book, Category, Review

ORDERING_FIELDS = {
    "-created_at": "-created_at",
    "price": "price",
    "-price": "-price",
    "-rating": "-avg_rating",
}


def books_with_rating():
    """Активные книги со средним рейтингом, посчитанным одним SQL-запросом."""
    return (
        Book.objects.filter(is_active=True)
        .select_related("category")
        .annotate(avg_rating=Coalesce(Avg("reviews__rating"), Value(0.0), output_field=FloatField()))
    )


@extend_schema_view(
    get=extend_schema(
        tags=["Каталог"],
        summary="Список категорий",
        description="Все категории с количеством активных книг в каждой.",
    )
)
class CategoryList(generics.ListAPIView):
    queryset = Category.objects.annotate(
        books_count=Count("books", filter=Q(books__is_active=True))
    ).order_by("name")
    serializer_class = books_serializer.CategorySerializer


@extend_schema_view(
    get=extend_schema(
        tags=["Каталог"],
        summary="Список книг",
        description="Активные книги с пагинацией по 12 штук, фильтром по категории, поиском и сортировкой.",
        parameters=[
            OpenApiParameter("category", OpenApiTypes.STR, description="Слаг категории, например `russkaya-klassika`"),
            OpenApiParameter("search", OpenApiTypes.STR, description="Поиск по названию и автору"),
            OpenApiParameter(
                "ordering", OpenApiTypes.STR, enum=list(ORDERING_FIELDS),
                description="Сортировка: новые, дешевле, дороже, по рейтингу. По умолчанию `-created_at`",
            ),
        ],
    )
)
class BooksList(generics.ListAPIView):
    serializer_class = books_serializer.BookListSerializer
    pagination_class = BookPagination

    def get_queryset(self):
        books = books_with_rating()
        params = self.request.query_params

        if category := params.get("category"):
            books = books.filter(category__slug=category)
        if search := params.get("search"):
            books = books.filter(Q(name__icontains=search) | Q(author__icontains=search))

        # сортировка только из белого списка, неизвестное значение игнорируется
        ordering = ORDERING_FIELDS.get(params.get("ordering"), "-created_at")
        return books.order_by(ordering, "id")


@extend_schema_view(
    get=extend_schema(
        tags=["Каталог"],
        summary="Книга по слагу",
        responses={200: books_serializer.BookDetailSerializer, 404: OpenApiResponse(description="Книга не найдена")},
    )
)
class BookDetail(generics.RetrieveAPIView):
    serializer_class = books_serializer.BookDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return books_with_rating().annotate(total_reviews=Count("reviews"))


@extend_schema_view(
    get=extend_schema(tags=["Отзывы"], summary="Отзывы к книге", description="Новые отзывы сверху."),
    post=extend_schema(
        tags=["Отзывы"],
        summary="Оставить отзыв",
        description="Нужна авторизация. Один пользователь может оставить к книге только один отзыв.",
        responses={
            201: books_serializer.ReviewSerializer,
            400: OpenApiResponse(description="Ошибка в данных или отзыв уже оставлен"),
            401: OpenApiResponse(description="Не авторизован"),
            404: OpenApiResponse(description="Книга не найдена"),
        },
    ),
)
class BookReview(generics.ListCreateAPIView):
    serializer_class = books_serializer.ReviewSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # генерация схемы drf-spectacular
            return Review.objects.none()
        return (
            Review.objects.filter(book__slug=self.kwargs["slug"])
            .select_related("user")
            .order_by("-created_at")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if getattr(self, "swagger_fake_view", False):
            return context
        book = get_object_or_404(Book, slug=self.kwargs["slug"], is_active=True)
        context.update({"user": self.request.user, "book": book})
        return context


@extend_schema_view(
    patch=extend_schema(
        tags=["Отзывы"],
        summary="Изменить свой отзыв",
        responses={
            200: books_serializer.ReviewSerializer,
            400: OpenApiResponse(description="Ошибка в данных"),
            403: OpenApiResponse(description="Это чужой отзыв"),
            404: OpenApiResponse(description="Отзыв не найден"),
        },
    ),
    delete=extend_schema(
        tags=["Отзывы"],
        summary="Удалить свой отзыв",
        responses={
            204: None,
            403: OpenApiResponse(description="Это чужой отзыв"),
            404: OpenApiResponse(description="Отзыв не найден"),
        },
    ),
)
class ReviewUpdateDelete(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ["patch", "delete"]
    permission_classes = [IsAuthenticated, IsReviewOwner]
    lookup_url_kwarg = "review_id"
    serializer_class = books_serializer.ReviewSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Review.objects.none()
        return Review.objects.filter(book__slug=self.kwargs["slug"]).select_related("user")
