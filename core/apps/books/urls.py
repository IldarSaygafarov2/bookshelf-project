from django.urls import path

from . import views

app_name = 'books'

urlpatterns = [
    path('', views.show_home_page, name='home-page'),
    path('books/<slug:slug>/', views.show_book_detail, name='book-detail'),
    path('<slug:slug>/review/create/', views.make_review, name='make-review'),
    path('<slug:slug>/reviews/<int:review_id>/edit/',
         views.edit_review_page, name='edit-review'),
    path('<slug:slug>/reviews/<int:review_id>/delete/',
         views.delete_review, name='delete-review')
]
