from django.urls import path

from . import views


app_name = 'cart'

urlpatterns = [
    path('', views.show_cart_page, name='cart-page'),
    path('clear/', views.clear_cart, name='clear-cart'),
    path('add/<int:book_id>/', views.add_to_cart, name='add-to-cart'),
    path('items/<int:cart_item_id>/update/', views.update_cart, name='update-cart'),
    path('checkout/', views.show_checkout_page, name='checkout-page'),
    path("orders/<int:pk>/cancel/", views.order_cancel, name="order_cancel"),
]
