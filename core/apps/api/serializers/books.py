from rest_framework import serializers

from core.apps.api.serializers.users import UserReviewSerializer
from core.apps.books.models import Book, Category, Review


class CategorySerializer(serializers.ModelSerializer):
    books_count = serializers.IntegerField(read_only=True)
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'books_count', 'created_at']

class BookCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['name', 'slug']


class BookListSerializer(serializers.ModelSerializer):
    cover = serializers.CharField(source='get_cover', read_only=True)
    rating = serializers.FloatField(source='get_avg_rating', read_only=True)
    class Meta:
        model = Book
        fields = ['id', 'name', 'slug', 'author', 'price', 'cover', 'rating']


class BookDetailSerializer(serializers.ModelSerializer):
    cover = serializers.CharField(source='get_cover', read_only=True)
    rating = serializers.FloatField(source='get_avg_rating', read_only=True)
    category = BookCategorySerializer(read_only=True, many=False)
    total_reviews = serializers.SerializerMethodField(read_only=True)

    def get_total_reviews(self, obj):
        return obj.reviews.count()

    class Meta:
        model = Book
        fields = ['id', 'name', 'slug', 'author', 'price', 'stock', 'cover', 'rating', 'total_reviews', 'category']


class ReviewSerializer(serializers.ModelSerializer):
    user = UserReviewSerializer(read_only=True, many=False)
    class Meta:
        model = Review
        fields = ['id', 'user', 'rating', 'text', 'created_at']

    def create(self, validated_data):
        user = self.context['user']
        book = self.context['book']
        if Review.objects.filter(user=user, book=book).exists():
            raise serializers.ValidationError({'message': 'Ваш отзыв уже оставлен'})
        return Review.objects.create(user=user, book=book, **validated_data)
