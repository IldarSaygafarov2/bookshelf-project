from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils.translation import gettext_lazy as _

from .models import User


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(
        label=_("Имя пользователя"),
        widget=forms.TextInput(
            attrs={
                "placeholder": _("Имя пользователя"),
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label=_("Пароль"),
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "placeholder": _("Пароль"),
                "autocomplete": "current-password",
            }
        ),
    )


class UserRegistrationForm(UserCreationForm):
    username = forms.CharField(
        label=_("Имя пользователя"),
        widget=forms.TextInput(
            attrs={
                "placeholder": _("Имя пользователя"),
                "autocomplete": "username",
            }
        ),
    )
    email = forms.EmailField(
        label="Email",
        help_text=_("На него придёт подтверждение заказа."),
        widget=forms.EmailInput(
            attrs={"placeholder": "Email", "autocomplete": "email"}
        ),
    )
    password1 = forms.CharField(
        label=_("Пароль"),
        strip=False,
        help_text=_("Не меньше 8 символов, не только цифры."),
        widget=forms.PasswordInput(
            attrs={"placeholder": _("Пароль"), "autocomplete": "new-password"}
        ),
    )
    password2 = forms.CharField(
        label=_("Повторите пароль"),
        strip=False,
        widget=forms.PasswordInput(
            attrs={"placeholder": _("Повторите пароль"), "autocomplete": "new-password"}
        ),
    )

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_("Этот email уже занят."))
        return email


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["avatar", "first_name", "last_name", "email", "phone"]
        labels = {
            "first_name": _("Имя"),
            "last_name": _("Фамилия"),
            "email": "Email",
            "phone": _("Телефон"),
        }
        widgets = {
            "avatar": forms.FileInput(attrs={"accept": "image/*"}),
            "first_name": forms.TextInput(),
            "last_name": forms.TextInput(),
            "email": forms.EmailInput(),
            "phone": forms.TextInput(attrs={"placeholder": "+998 90 123-45-67"}),
        }
