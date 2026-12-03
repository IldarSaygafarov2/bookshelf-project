from django import forms

from .services import CITY_CHOICES, DELIVERY_METHOD_CHOICES, PAYMENT_METHOD_CHOICES


class QuantityForm(forms.Form):
    quantity = forms.IntegerField(min_value=0)


class CheckoutForm(forms.Form):
    # max_length совпадает с полями модели OrderDelivery, иначе PostgreSQL вернёт ошибку
    first_name = forms.CharField(max_length=50)
    last_name = forms.CharField(max_length=60)
    phone = forms.CharField(max_length=15)
    email = forms.EmailField()
    delivery_method = forms.ChoiceField(
        choices=DELIVERY_METHOD_CHOICES, widget=forms.RadioSelect, initial="courier",
    )
    city = forms.ChoiceField(choices=CITY_CHOICES)
    address = forms.CharField(max_length=100, required=False)
    comment = forms.CharField(widget=forms.Textarea, required=False, max_length=500)
    payment_method = forms.ChoiceField(
        choices=PAYMENT_METHOD_CHOICES, widget=forms.RadioSelect, initial="on_delivery",
    )
    agree = forms.BooleanField(required=True)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("delivery_method") != "pickup" and not cleaned.get("address"):
            self.add_error("address", "Укажите адрес доставки.")
        return cleaned
