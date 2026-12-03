from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from core.apps.api.serializers import books as books_serializer
from core.apps.books.models import Category, Book, Review


class CategoryList(generics.ListAPIView):
    queryset = Category.objects.annotate(
        books_count=Count('books')
    )
    serializer_class = books_serializer.CategorySerializer


class BooksList(generics.ListAPIView):
    queryset = Book.objects.all()
    serializer_class = books_serializer.BookListSerializer


class BookDetail(generics.RetrieveAPIView):
    queryset = Book.objects.all()
    serializer_class = books_serializer.BookDetailSerializer
    lookup_field = 'slug'


class BookReview(generics.ListCreateAPIView):
    queryset = Review.objects.all()
    serializer_class = books_serializer.ReviewSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'slug'

    def get_queryset(self):
        return Review.objects.filter(book__slug=self.kwargs['slug'])

    def get_serializer_context(self):
        book = get_object_or_404(Book, slug=self.kwargs['slug'])
        context = super().get_serializer_context()
        context.update({'user': self.request.user, 'book': book})
        return context


class ReviewUpdateDelete(generics.RetrieveUpdateDestroyAPIView):
    http_method_names = ['patch', 'delete']
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = 'review_id'
    serializer_class = books_serializer.ReviewSerializer

    def get_queryset(self):
        return Review.objects.filter(book__slug=self.kwargs['slug'], pk=self.kwargs['review_id'])
