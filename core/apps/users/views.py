from django.shortcuts import render, redirect
from .forms import UserLoginForm, UserRegistrationForm, UserUpdateForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages


def show_login_page(request):
    if request.method == 'POST':
        form = UserLoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, 'Вы вошли в аккаунт!')
            return redirect('books:home-page')
        else:
            messages.error(request, f'Что-то пошло не так, попробуйте снова')
            return redirect('users:login-page')
    else:
        form = UserLoginForm()

    context = {
        'form': form
    }
    return render(request, 'users/login.html', context)


def show_registration_page(request):
    if request.method == 'POST':
        form = UserRegistrationForm(data=request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Аккаунт создан!')
            return redirect('users:login-page')
        else:
            messages.error(request, 'Что-то пошло не так. Попробуйте снова!')
    else:
        form = UserRegistrationForm()

    context = {
        'form': form
    }
    return render(request, 'users/registration.html', context)


@login_required(login_url='users:login-page')
def show_profile_page(request):
    if request.method == 'POST':
        form = UserUpdateForm(data=request.POST, files=request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Данные аккаунта изменены')
            return redirect('users:profile-page')
        else:
            messages.error(request, 'Что-то пошло не так. Попробуйте снова')
    else:
        form = UserUpdateForm(instance=request.user)
    context = {
        'form': form
    }
    return render(request, 'users/profile.html', context)


def logout_user(request):
    logout(request)
    messages.success(request, 'Вы вышли из аккаунта')
    return redirect('books:home-page')