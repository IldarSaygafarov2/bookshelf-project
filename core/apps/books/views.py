from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, FloatField, Q, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import SORT_CHOICES, SORT_FIELDS, BookFilterForm, ReviewForm
from .models import Book, Review

BOOKS_PER_PAGE = 12


def active_books():
    """Активные книги со средним рейтингом и числом отзывов — одним запросом."""
    return (
        Book.objects.filter(is_active=True)
        .select_related("category")
        .annotate(
            avg_rating=Coalesce(Avg("reviews__rating"), Value(0.0), output_field=FloatField()),
            reviews_count=Count("reviews"),
        )
    )


def show_home_page(request):
    form = BookFilterForm(request.GET)
    form.is_valid()  # неверные значения (например, price_min=abc) просто не попадут в cleaned_data
    filters = form.cleaned_data

    books = active_books()
    if q := filters.get("q"):
        books = books.filter(Q(name__icontains=q) | Q(author__icontains=q))
    if category := filters.get("category"):
        books = books.filter(category__slug=category)
    if (price_min := filters.get("price_min")) is not None:
        books = books.filter(price__gte=price_min)
    if (price_max := filters.get("price_max")) is not None:
        books = books.filter(price__lte=price_max)
    if filters.get("in_stock"):
        books = books.filter(stock__gt=0)

    sort = filters.get("sort") or "-created_at"
    books = books.order_by(SORT_FIELDS[sort], "id")

    paginator = Paginator(books, BOOKS_PER_PAGE)
    page = paginator.get_page(request.GET.get("page"))

    context = {
        "books": page,
        "filters": filters,
        "sort": sort,
        "sort_choices": SORT_CHOICES,
        "found_books": paginator.count,
        "all_books_count": Book.objects.filter(is_active=True).count(),
    }
    return render(request, "books/index.html", context)


def show_book_detail(request, slug):
    book = get_object_or_404(active_books(), slug=slug)
    reviews = book.reviews.select_related("user").order_by("-created_at")
    user_review = None
    if request.user.is_authenticated:
        user_review = next((r for r in reviews if r.user_id == request.user.id), None)

    context = {
        "book": book,
        "reviews": reviews,
        "user_review": user_review,
        "form": ReviewForm(),
    }
    return render(request, "books/detail.html", context)


@require_POST
@login_required(login_url="users:login-page")
def make_review(request, slug):
    book = get_object_or_404(Book, slug=slug, is_active=True)
    if Review.objects.filter(book=book, user=request.user).exists():
        messages.error(request, _("Вы уже оставили отзыв на эту книгу."))
        return redirect("books:book-detail", slug)

    form = ReviewForm(request.POST)
    if form.is_valid():
        form.instance.book = book
        form.instance.user = request.user
        form.save()
        messages.success(request, _("Ваш отзыв успешно оставлен!"))
    else:
        messages.error(request, _("Выберите оценку от 1 до 5 и напишите текст отзыва."))
    return redirect("books:book-detail", slug)


@login_required(login_url="users:login-page")
def edit_review_page(request, slug, review_id):
    # чужой отзыв не найдётся — 404
    review = get_object_or_404(Review, pk=review_id, book__slug=slug, user=request.user)
    form = ReviewForm(request.POST or None, instance=review)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Отзыв успешно изменён!"))
        return redirect("books:book-detail", slug)

    context = {
        "book": review.book,
        "review": review,
        "form": form,
    }
    return render(request, "books/edit_review.html", context)


@login_required(login_url="users:login-page")
def delete_review(request, slug, review_id):
    review = get_object_or_404(Review, pk=review_id, book__slug=slug, user=request.user)

    if request.method == "POST":
        review.delete()
        messages.success(request, _("Ваш отзыв удалён!"))
        return redirect("books:book-detail", slug)

    context = {
        "book": review.book,
        "review": review,
    }
    return render(request, "books/review_confirm_delete.html", context)
