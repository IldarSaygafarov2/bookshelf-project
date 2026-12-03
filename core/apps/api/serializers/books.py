from rest_framework import serializers

from core.apps.api.serializers import base as base_serializers
from core.apps.api.serializers.base import BookCategorySerializer
from core.apps.books.models import Book, Category, Review


class CategorySerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True, help_text="Количество активных книг")

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "books_count", "created_at"]


class BookListSerializer(serializers.ModelSerializer):
    cover = serializers.CharField(source="get_cover", read_only=True)
    rating = serializers.FloatField(source="get_avg_rating", read_only=True, help_text="Средняя оценка, 0–5")

    class Meta:
        model = Book
        fields = ["id", "name", "slug", "author", "price", "cover", "rating"]


class BookDetailSerializer(serializers.ModelSerializer):
    cover = serializers.CharField(source="get_cover", read_only=True)
    rating = serializers.FloatField(source="get_avg_rating", read_only=True, help_text="Средняя оценка, 0–5")
    category = BookCategorySerializer(read_only=True, many=False)
    total_reviews = serializers.IntegerField(read_only=True, help_text="Количество отзывов")

    class Meta:
        model = Book
        fields = [
            "id",
            "name",
            "slug",
            "author",
            "description",
            "price",
            "stock",
            "cover",
            "rating",
            "total_reviews",
            "category",
        ]


class ReviewSerializer(serializers.ModelSerializer):
    user = base_serializers.UserReviewSerializer(read_only=True, many=False)
    rating = serializers.IntegerField(min_value=1, max_value=5, help_text="Оценка от 1 до 5")

    class Meta:
        model = Review
        fields = ["id", "user", "rating", "text", "created_at"]

    def create(self, validated_data):
        user = self.context["user"]
        book = self.context["book"]
        if Review.objects.filter(user=user, book=book).exists():
            raise serializers.ValidationError({"message": "Ваш отзыв уже оставлен"})
        return Review.objects.create(user=user, book=book, **validated_data)


class ReviewForUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ["id", "rating", "text", "created_at"]
