from django.shortcuts import render, redirect
from .forms import UserLoginForm, UserRegistrationForm, UserUpdateForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required


def show_login_page(request):
    if request.method == 'POST':
        form = UserLoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('books:home-page')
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
            return redirect('users:login-page')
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
            return redirect('users:profile-page')
    else:
        form = UserUpdateForm(instance=request.user)
    context = {
        'form': form
    }
    return render(request, 'users/profile.html', context)


def logout_user(request):
    logout(request)
    return redirect('books:home-page')