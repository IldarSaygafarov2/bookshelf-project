from django.db.models import Count, Q
from django.template import Library

from core.apps.books.models import Category

register = Library()


@register.simple_tag
def get_categories():
    return Category.objects.annotate(
        total_books=Count("books", filter=Q(books__is_active=True))
    ).order_by("name")


@register.filter
def range_item(value):
    return range(1, int(value) + 1)
