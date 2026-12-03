from rest_framework import serializers
from core.apps.books.models import Category
from core.apps.users.models import User


class UserReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name"]


class BookCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["name", "slug"]
