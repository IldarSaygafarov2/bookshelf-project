from django.shortcuts import render, get_object_or_404, redirect
from .models import Book, Category, Review
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg


def show_home_page(request):
    query_data = request.GET
    books = Book.objects.all()
    total_books = books.count()
    if category_q := query_data.get('category'):
        books = books.filter(category__slug=category_q)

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
        return redirect('books:book-detail', slug)
    context = {
        'book': book,
        'review': review
    }
    return render(request, 'books/review_confirm_delete.html', context)
