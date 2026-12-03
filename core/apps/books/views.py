from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from .models import Book, Category, Review
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg


def show_home_page(request):
    query_data = request.GET
    print(query_data)
    books = Book.objects.annotate(Avg('reviews__rating'))
    total_books = books.count()

    if category_q := query_data.get('category'):
        books = books.filter(category__slug=category_q)

    if sort_q := query_data.get('sort'):
        if sort_q == '-rating__avg':
            sort_q = 'reviews__rating__avg'
        books = books.order_by(sort_q)

    paginator = Paginator(books, 3)
    page_number = request.GET.get('page')
    books = paginator.get_page(page_number)

    context = {
        'books': books,
        'total_books': total_books
    }
    return render(request, 'books/index.html', context)


@login_required(login_url='users:login-page')
def make_review(request, slug):
    book = get_object_or_404(Book, slug=slug)
    post_data = request.POST

    Review.objects.create(
        book=book,
        user=request.user,
        rating=post_data.get('rating'),
        text=post_data.get('text')
    )
    messages.success(request, 'Ваш отзыв успешно оставлен!')
    return redirect('books:book-detail', slug)


def show_book_detail(request, slug):
    book = get_object_or_404(Book, slug=slug)

    context = {
        'book': book
    }
    return render(request, 'books/detail.html', context)

@login_required(login_url='users:login-page')
def edit_review_page(request, slug, review_id):
    book = get_object_or_404(Book, slug=slug)
    review = get_object_or_404(Review, pk=review_id)

    if request.method == 'POST':
        post_data = request.POST
        review.rating = post_data.get('rating')
        review.text = post_data.get('text')
        review.save()
        messages.success(request, 'Отзыв успешно изменен!')
        return redirect('books:book-detail', slug)

    context = {
        'book': book,
        'review': review
    }
    return render(request, 'books/edit_review.html', context)


def delete_review(request, slug, review_id):
    book = get_object_or_404(Book, slug=slug)
    review = get_object_or_404(Review, pk=review_id, book__slug=slug)

    if request.method == 'POST':
        review.delete()
        messages.success(request, 'Ваш отзыв удален!')
        return redirect('books:book-detail', slug)
    context = {
        'book': book,
        'review': review
    }

    return render(request, 'books/review_confirm_delete.html', context)
