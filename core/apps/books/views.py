from django.shortcuts import render


def show_home_page(request):
    return render(request, 'books/index.html')


def show_book_detail(request, slug):
    return render(request, 'books/detail.html')


def edit_review_page(request, slug, review_id):
    return render(request, 'books/edit_review.html')


def delete_review(request, slug):
    return render(request, 'books/review_confirm_delete.html')
