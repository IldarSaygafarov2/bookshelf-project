from django.shortcuts import render


def show_login_page(request):
    return render(request, 'users/login.html')


def show_registration_page(request):
    return render(request, 'users/registration.html')


def show_profile_page(request):
    return render(request, 'users/profile.html')
