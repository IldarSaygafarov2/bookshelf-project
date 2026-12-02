from django.template import Library
from django.db.models import Count
from core.apps.books.models import Category


register = Library()


@register.simple_tag
def get_categories():
    return Category.objects.annotate(total_books=Count('books__id'))


@register.filter
def range_item(value):
    return range(1, int(value) + 1)