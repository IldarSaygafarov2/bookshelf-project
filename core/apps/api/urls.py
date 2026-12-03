from rest_framework_simplejwt.views import TokenObtainPairView

from .views import books as books_views
from .views import cart as cart_views
from .views import users as users_views

from django.urls import path

urlpatterns = [
    # users views
    path("auth/register/", users_views.UserRegistrationView.as_view(), name="user-register"),
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/me/', users_views.get_update_user),
    # books views
    path('categories/', books_views.CategoryList.as_view()),
    path('books/', books_views.BooksList.as_view(), ),
    path('books/<slug:slug>/', books_views.BookDetail.as_view(), ),
    path('books/<slug:slug>/reviews/', books_views.BookReview.as_view()),
    path('books/<slug:slug>/reviews/<int:review_id>/', books_views.ReviewUpdateDelete.as_view()),
    # cart views
    path('cart/', cart_views.get_user_cart),
    path('cart/items/', cart_views.add_to_cart),
    path('cart/items/<int:cart_item_id>/', cart_views.update_delete_cart_item),
    path('orders/', cart_views.get_create_orders),
    path('orders/<int:order_id>/', cart_views.get_order_detail),
    path('orders/<int:order_id>/cancel/', cart_views.cancel_order),
    path('orders/<int:order_id>/status/', cart_views.update_order_status),

]

