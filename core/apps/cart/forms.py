from django import forms

class QuantityForm(forms.Form):
    quantity = forms.IntegerField(min_value=0)



class CheckoutForm(forms.Form):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    phone = forms.CharField(max_length=20)
    email = forms.EmailField()
    delivery_method = forms.ChoiceField(
        choices=[("courier", "Курьером по Ташкенту"), ("pickup", "Самовывоз"), ("post", "Почтой")],
        widget=forms.RadioSelect, initial="courier",
    )
    city = forms.ChoiceField(choices=[("tashkent", "Ташкент"), ("samarkand", "Самарканд"),
                                      ("bukhara", "Бухара"), ("namangan", "Наманган"),
                                      ("andijan", "Андижан"), ("fergana", "Фергана"), ("nukus", "Нукус")])
    address = forms.CharField(max_length=255, required=False)
    comment = forms.CharField(widget=forms.Textarea, required=False, max_length=500)
    payment_method = forms.ChoiceField(
        choices=[("on_delivery", "При получении"), ("card", "Картой онлайн")],
        widget=forms.RadioSelect, initial="on_delivery",
    )
    agree = forms.BooleanField(required=True)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("delivery_method") != "pickup" and not cleaned.get("address"):
            self.add_error("address", "Укажите адрес доставки.")
        return cleaned