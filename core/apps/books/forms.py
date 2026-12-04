from django import forms
from django.utils.translation import gettext_lazy as _

from .models import Review

SORT_CHOICES = [
    ("-created_at", _("Сначала новые")),
    ("price", _("Сначала дешёвые")),
    ("-price", _("Сначала дорогие")),
    ("-rating", _("По рейтингу")),
]

# значение из GET → поле для order_by (белый список, чужие значения не попадут в запрос)
SORT_FIELDS = {
    "-created_at": "-created_at",
    "price": "price",
    "-price": "-price",
    "-rating": "-avg_rating",
}


class BookFilterForm(forms.Form):
    """Все параметры каталога из GET-запроса: поиск, категория, цена, наличие, сортировка."""

    q = forms.CharField(required=False, max_length=100)
    category = forms.SlugField(required=False)
    price_min = forms.IntegerField(required=False, min_value=0)
    price_max = forms.IntegerField(required=False, min_value=0)
    in_stock = forms.BooleanField(required=False)
    sort = forms.ChoiceField(required=False, choices=SORT_CHOICES)

    def clean_sort(self):
        return self.cleaned_data["sort"] or "-created_at"


class ReviewForm(forms.ModelForm):
    rating = forms.TypedChoiceField(choices=[(i, i) for i in range(1, 6)], coerce=int)

    class Meta:
        model = Review
        fields = ["rating", "text"]
