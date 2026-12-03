from decimal import Decimal

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from core.apps.books.models import Book, Category, Review
from core.apps.cart.models import Cart, CartItem, Order

User = get_user_model()
PASSWORD = "Strong-pass-2026"


class BaseAPITestCase(APITestCase):
    """Общие данные: категория, две книги и два пользователя."""

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Русская классика", slug="russkaya-klassika")
        cls.book = Book.objects.create(
            name="Идиот", slug="idiot", author="Ф. М. Достоевский", category=cls.category,
            description="Роман", price=Decimal("120000"), stock=2,
        )
        cls.other_book = Book.objects.create(
            name="Ревизор", slug="revizor", author="Н. В. Гоголь", category=cls.category,
            description="Комедия", price=Decimal("50000"), stock=10,
        )
        cls.user = User.objects.create_user("aziz", "aziz@example.com", PASSWORD)
        cls.other_user = User.objects.create_user("olga", "olga@example.com", PASSWORD)

    def put_in_cart(self, user, book, quantity):
        cart, _ = Cart.objects.get_or_create(user=user)
        return CartItem.objects.create(cart=cart, book=book, quantity=quantity)

    def place_order(self, quantity=2):
        self.client.force_authenticate(self.user)
        self.put_in_cart(self.user, self.book, quantity)
        return self.client.post("/api/orders/", {
            "first_name": "Азиз", "last_name": "Каримов", "phone": "+998901234567",
            "email": "aziz@example.com", "delivery_method": "courier", "city": "tashkent",
            "address": "ул. Навои, 30", "payment_method": "on_delivery",
        })


class AuthTests(BaseAPITestCase):
    def test_register_does_not_return_password(self):
        response = self.client.post("/api/auth/register/", {
            "username": "newuser", "email": "new@example.com",
            "password": PASSWORD, "password2": PASSWORD,
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        self.assertTrue(User.objects.get(username="newuser").check_password(PASSWORD))

    def test_register_rejects_different_passwords(self):
        response = self.client.post("/api/auth/register/", {
            "username": "newuser", "email": "new@example.com",
            "password": PASSWORD, "password2": "Another-pass-2026",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password2", response.data)
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_profile_requires_jwt_token(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, status.HTTP_401_UNAUTHORIZED)

        tokens = self.client.post("/api/auth/token/", {"username": "aziz", "password": PASSWORD}).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        response = self.client.get("/api/auth/me/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "aziz")


class BookTests(BaseAPITestCase):
    def test_book_list_hides_inactive_books_and_shows_rating(self):
        Book.objects.filter(pk=self.other_book.pk).update(is_active=False)
        Review.objects.create(user=self.user, book=self.book, rating=5, text="Отлично")
        Review.objects.create(user=self.other_user, book=self.book, rating=4, text="Хорошо")

        response = self.client.get("/api/books/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["slug"], "idiot")
        self.assertEqual(response.data["results"][0]["rating"], 4.5)

    def test_user_can_review_book_only_once(self):
        self.client.force_authenticate(self.user)
        url = "/api/books/idiot/reviews/"
        first = self.client.post(url, {"rating": 5, "text": "Отличная книга"})
        second = self.client.post(url, {"rating": 3, "text": "Передумал"})
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Review.objects.filter(book=self.book).count(), 1)

    def test_only_author_can_edit_review(self):
        review = Review.objects.create(user=self.user, book=self.book, rating=5, text="Отлично")
        url = f"/api/books/idiot/reviews/{review.pk}/"

        self.client.force_authenticate(self.other_user)
        self.assertEqual(self.client.patch(url, {"rating": 1}).status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.patch(url, {"rating": 4}).status_code, status.HTTP_200_OK)
        review.refresh_from_db()
        self.assertEqual(review.rating, 4)


class CartTests(BaseAPITestCase):
    def test_adding_same_book_increases_quantity(self):
        self.client.force_authenticate(self.user)
        self.client.post("/api/cart/items/", {"book": self.other_book.pk})
        response = self.client.post("/api/cart/items/", {"book": self.other_book.pk, "quantity": 2})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items_count"], 3)
        self.assertEqual(Decimal(response.data["total_price"]), Decimal("150000"))

    def test_cannot_add_more_than_in_stock(self):
        self.client.force_authenticate(self.user)
        response = self.client.post("/api/cart/items/", {"book": self.book.pk, "quantity": 3})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(CartItem.objects.exists())

    def test_cannot_change_other_users_cart_item(self):
        item = self.put_in_cart(self.other_user, self.book, 1)
        self.client.force_authenticate(self.user)
        url = f"/api/cart/items/{item.pk}/"

        self.assertEqual(self.client.patch(url, {"quantity": 2}).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(CartItem.objects.filter(pk=item.pk, quantity=1).exists())


class OrderTests(BaseAPITestCase):
    def test_order_is_created_from_cart(self):
        response = self.place_order(quantity=2)  # покупаем все экземпляры книги

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["total"], 240_000)  # от 200 000 курьер бесплатный
        self.assertEqual(response.data["items"][0]["title"], "Идиот")
        self.assertEqual(response.data["delivery"]["price"], 0)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 0)
        self.assertFalse(CartItem.objects.filter(cart__user=self.user).exists())

    def test_cancel_order_returns_books_to_stock(self):
        order_id = self.place_order(quantity=1).data["id"]
        response = self.client.post(f"/api/orders/{order_id}/cancel/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], Order.Status.CANCELLED)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 2)

    def test_only_admin_can_change_order_status(self):
        order_id = self.place_order(quantity=1).data["id"]
        url = f"/api/orders/{order_id}/status/"

        self.assertEqual(self.client.patch(url, {"status": "paid"}).status_code, status.HTTP_403_FORBIDDEN)

        admin = User.objects.create_user("admin", "admin@example.com", PASSWORD, is_staff=True)
        self.client.force_authenticate(admin)
        response = self.client.patch(url, {"status": "paid"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Order.objects.get(pk=order_id).status, Order.Status.PAID)
