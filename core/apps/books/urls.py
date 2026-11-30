from django.urls import path

from . import views

app_name = 'books'

urlpatterns = [
    path('', views.show_home_page, name='home-page')
]
