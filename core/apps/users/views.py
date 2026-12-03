from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import UserLoginForm, UserRegistrationForm, UserUpdateForm


def _safe_next(request):
    """Адрес из ?next=, если он ведёт на наш же сайт (защита от открытого редиректа)."""
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    if url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return ""


def show_login_page(request):
    if request.user.is_authenticated:
        return redirect("books:home-page")

    form = UserLoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        messages.success(request, _("Вы вошли в аккаунт!"))
        return redirect(_safe_next(request) or "books:home-page")

    context = {
        "form": form,
        "next": _safe_next(request),
    }
    return render(request, "users/login.html", context)


def show_registration_page(request):
    if request.user.is_authenticated:
        return redirect("books:home-page")

    form = UserRegistrationForm(data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Аккаунт создан! Теперь войдите."))
        return redirect("users:login-page")

    context = {"form": form}
    return render(request, "users/registration.html", context)


@login_required(login_url="users:login-page")
def show_profile_page(request):
    if request.method == "POST":
        form = UserUpdateForm(
            data=request.POST, files=request.FILES, instance=request.user
        )
        if form.is_valid():
            form.save()
            messages.success(request, _("Данные аккаунта изменены"))
            return redirect("users:profile-page")
        messages.error(request, _("Проверьте правильность заполнения полей"))
    else:
        form = UserUpdateForm(instance=request.user)

    context = {
        "form": form,
        "reviews": request.user.reviews.select_related("book").order_by("-created_at"),
        "orders": request.user.orders.prefetch_related("order_items").order_by(
            "-created_at"
        ),
    }
    return render(request, "users/profile.html", context)


@require_POST
def logout_user(request):
    logout(request)
    messages.success(request, _("Вы вышли из аккаунта"))
    return redirect("books:home-page")
