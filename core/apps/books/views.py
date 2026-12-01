from django.shortcuts import render, get_object_or_404, redirect
from .models import Book, Category, Review
from django.contrib.auth.decorators import login_required


def show_home_page(request):
    query_data = request.GET
    books = Book.objects.all()
    if category_q := query_data.get('category'):
        books = books.filter(category__slug=category_q)

    context = {
        'books': books,
        'total_books': books.count()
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


def edit_review_page(request, slug, review_id):
    return render(request, 'books/edit_review.html')


def delete_review(request, slug):
    return render(request, 'books/review_confirm_delete.html')
