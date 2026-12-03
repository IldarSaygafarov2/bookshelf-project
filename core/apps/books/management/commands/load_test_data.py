import random
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import translation

from core.apps.books.models import Book, Category, Review

User = get_user_model()

# slug: (название ru, название uz, короткое описание для книг категории)
CATEGORIES = {
    "russkaya-klassika": (
        "Русская классика",
        "Rus klassikasi",
        "Одно из ключевых произведений русской классической литературы.",
    ),
    "zarubezhnaya-klassika": (
        "Зарубежная классика",
        "Xorijiy klassika",
        "Классика мировой литературы, которую читают уже не одно поколение.",
    ),
    "uzbekskaya-literatura": (
        "Узбекская литература",
        "O'zbek adabiyoti",
        "Знаковое произведение узбекской литературы.",
    ),
    "poeziya": (
        "Поэзия",
        "She'riyat",
        "Поэтическое произведение, вошедшее в золотой фонд литературы.",
    ),
    "fantastika": (
        "Фантастика",
        "Fantastika",
        "Классика научной фантастики о людях, открытиях и будущем.",
    ),
}

# slug книги, название, автор, slug категории
BOOKS = [
    (
        "prestuplenie-i-nakazanie",
        "Преступление и наказание",
        "Ф. М. Достоевский",
        "russkaya-klassika",
    ),
    ("idiot", "Идиот", "Ф. М. Достоевский", "russkaya-klassika"),
    (
        "bratya-karamazovy",
        "Братья Карамазовы",
        "Ф. М. Достоевский",
        "russkaya-klassika",
    ),
    ("vojna-i-mir", "Война и мир", "Л. Н. Толстой", "russkaya-klassika"),
    ("anna-karenina", "Анна Каренина", "Л. Н. Толстой", "russkaya-klassika"),
    ("mertvye-dushi", "Мёртвые души", "Н. В. Гоголь", "russkaya-klassika"),
    ("revizor", "Ревизор", "Н. В. Гоголь", "russkaya-klassika"),
    ("ottsy-i-deti", "Отцы и дети", "И. С. Тургенев", "russkaya-klassika"),
    (
        "geroy-nashego-vremeni",
        "Герой нашего времени",
        "М. Ю. Лермонтов",
        "russkaya-klassika",
    ),
    ("vishnyovyy-sad", "Вишнёвый сад", "А. П. Чехов", "russkaya-klassika"),
    ("oblomov", "Обломов", "И. А. Гончаров", "russkaya-klassika"),
    ("master-i-margarita", "Мастер и Маргарита", "М. А. Булгаков", "russkaya-klassika"),
    (
        "gordost-i-predubezhdenie",
        "Гордость и предубеждение",
        "Джейн Остин",
        "zarubezhnaya-klassika",
    ),
    (
        "graf-monte-kristo",
        "Граф Монте-Кристо",
        "Александр Дюма",
        "zarubezhnaya-klassika",
    ),
    ("tri-mushketera", "Три мушкетёра", "Александр Дюма", "zarubezhnaya-klassika"),
    ("otverzhennye", "Отверженные", "Виктор Гюго", "zarubezhnaya-klassika"),
    (
        "sobor-parizhskoy-bogomateri",
        "Собор Парижской Богоматери",
        "Виктор Гюго",
        "zarubezhnaya-klassika",
    ),
    ("dzheyn-eyr", "Джейн Эйр", "Шарлотта Бронте", "zarubezhnaya-klassika"),
    ("grozovoy-pereval", "Грозовой перевал", "Эмили Бронте", "zarubezhnaya-klassika"),
    (
        "velikiy-getsbi",
        "Великий Гэтсби",
        "Фрэнсис Скотт Фицджеральд",
        "zarubezhnaya-klassika",
    ),
    ("starik-i-more", "Старик и море", "Эрнест Хемингуэй", "zarubezhnaya-klassika"),
    ("don-kihot", "Дон Кихот", "Мигель де Сервантес", "zarubezhnaya-klassika"),
    ("gospozha-bovari", "Госпожа Бовари", "Гюстав Флобер", "zarubezhnaya-klassika"),
    ("minuvshie-dni", "Минувшие дни", "Абдулла Кадыри", "uzbekskaya-literatura"),
    (
        "skorpion-iz-altarya",
        "Скорпион из алтаря",
        "Абдулла Кадыри",
        "uzbekskaya-literatura",
    ),
    ("noch-i-den", "Ночь и день", "Абдулхамид Чулпан", "uzbekskaya-literatura"),
    ("zvyozdnye-nochi", "Звёздные ночи", "Пиримкул Кадыров", "uzbekskaya-literatura"),
    (
        "sokrovishcha-ulugbeka",
        "Сокровища Улугбека",
        "Адыл Якубов",
        "uzbekskaya-literatura",
    ),
    ("shaytanat", "Шайтанат", "Тахир Малик", "uzbekskaya-literatura"),
    ("baburname", "Бабур-наме", "Захириддин Мухаммад Бабур", "uzbekskaya-literatura"),
    ("ozornik", "Озорник", "Гафур Гулям", "uzbekskaya-literatura"),
    ("dela-mirskie", "Дела мирские", "Уткир Хашимов", "uzbekskaya-literatura"),
    (
        "mezhdu-dvuh-dverey",
        "Между двух дверей",
        "Уткир Хашимов",
        "uzbekskaya-literatura",
    ),
    ("sinchalak", "Синчалак", "Абдулла Каххар", "uzbekskaya-literatura"),
    ("evgeniy-onegin", "Евгений Онегин", "А. С. Пушкин", "poeziya"),
    ("ruslan-i-lyudmila", "Руслан и Людмила", "А. С. Пушкин", "poeziya"),
    ("mtsyri", "Мцыри", "М. Ю. Лермонтов", "poeziya"),
    ("demon", "Демон", "М. Ю. Лермонтов", "poeziya"),
    (
        "komu-na-rusi-zhit-horosho",
        "Кому на Руси жить хорошо",
        "Н. А. Некрасов",
        "poeziya",
    ),
    ("hamsa", "Хамса", "Алишер Навои", "poeziya"),
    ("rubai", "Рубаи", "Омар Хайям", "poeziya"),
    ("bozhestvennaya-komediya", "Божественная комедия", "Данте Алигьери", "poeziya"),
    ("faust", "Фауст", "Иоганн Вольфганг Гёте", "poeziya"),
    ("dvenadtsat", "Двенадцать", "А. А. Блок", "poeziya"),
    ("anna-snegina", "Анна Снегина", "С. А. Есенин", "poeziya"),
    ("chelovek-amfibiya", "Человек-амфибия", "А. Р. Беляев", "fantastika"),
    (
        "golova-professora-douelya",
        "Голова профессора Доуэля",
        "А. Р. Беляев",
        "fantastika",
    ),
    ("aelita", "Аэлита", "А. Н. Толстой", "fantastika"),
    (
        "giperboloid-inzhenera-garina",
        "Гиперболоид инженера Гарина",
        "А. Н. Толстой",
        "fantastika",
    ),
    ("mashina-vremeni", "Машина времени", "Герберт Уэллс", "fantastika"),
    ("voyna-mirov", "Война миров", "Герберт Уэллс", "fantastika"),
    (
        "dvadtsat-tysyach-lye-pod-vodoy",
        "Двадцать тысяч льё под водой",
        "Жюль Верн",
        "fantastika",
    ),
    ("tainstvennyy-ostrov", "Таинственный остров", "Жюль Верн", "fantastika"),
    ("frankenshteyn", "Франкенштейн", "Мэри Шелли", "fantastika"),
    ("solyaris", "Солярис", "Станислав Лем", "fantastika"),
    (
        "piknik-na-obochine",
        "Пикник на обочине",
        "Аркадий и Борис Стругацкие",
        "fantastika",
    ),
]

USERS = [
    {
        "username": "admin",
        "email": "admin@bookshelf.uz",
        "first_name": "Админ",
        "last_name": "BookShelf",
        "phone": "+998901112233",
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "aziz",
        "email": "aziz@example.com",
        "first_name": "Азиз",
        "last_name": "Каримов",
        "phone": "+998901234567",
        "is_staff": False,
        "is_superuser": False,
    },
]

REVIEW_TEXTS = {
    5: [
        "Одна из лучших книг, что я читал. Однозначно рекомендую!",
        "Перечитываю уже второй раз и снова в восторге. Отличное издание.",
    ],
    4: [
        "Хорошая книга, читается легко. Издание качественное.",
        "Понравилось, хотя местами затянуто. Бумага и переплёт отличные.",
    ],
    3: [
        "Неплохо, но ожидал большего.",
        "Интересный сюжет, но перевод местами тяжеловат.",
    ],
}

COVERS_DIR = Path(settings.BASE_DIR) / "static" / "img" / "covers"


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="BookShelf2026!",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        rnd = random.Random(42)
        with translation.override(settings.MODELTRANSLATION_DEFAULT_LANGUAGE):
            categories = self._load_categories()
            books_created, books_skipped = self._load_books(categories, rnd)
        users = self._load_users(options["password"])
        reviews_created = self._load_reviews(users, rnd)

        self.stdout.write(
            self.style.SUCCESS(
                f"Готово: категорий {len(categories)}, книг добавлено {books_created} "
                f"(уже были {books_skipped}), отзывов добавлено {reviews_created}."
            )
        )
        self.stdout.write("Пользователи:")
        for user in users:
            role = "администратор" if user.is_superuser else "покупатель"
            self.stdout.write(f"  {user.username} / {options['password']} — {role}")

    def _load_categories(self):
        categories = {}
        for slug, (name_ru, name_uz, _) in CATEGORIES.items():
            category, created = Category.objects.get_or_create(
                slug=slug, defaults={"name": name_ru}
            )
            if not category.name_uz:
                category.name_uz = name_uz
                category.save(update_fields=["name_uz", "updated_at"])
            categories[slug] = category
        return categories

    def _load_books(self, categories, rnd):
        created = skipped = 0
        for slug, name, author, category_slug in BOOKS:
            price = Decimal(rnd.randrange(35_000, 160_000, 1_000))
            stock = rnd.randint(3, 40)
            pages = rnd.randrange(160, 900, 16)

            # книга могла попасть в базу раньше (например, из books_app_dump.json) — не трогаем её
            if Book.objects.filter(Q(slug=slug) | Q(name=name)).exists():
                skipped += 1
                continue

            book = Book.objects.create(
                slug=slug,
                name=name,
                author=author,
                category=categories[category_slug],
                description=(
                    f"«{name}» — {author}. {CATEGORIES[category_slug][2]} "
                    f"Издание в твёрдом переплёте, {pages} страниц."
                ),
                price=price,
                stock=stock,
            )
            self._attach_cover(book)
            created += 1
        return created, skipped

    def _attach_cover(self, book):
        source = COVERS_DIR / f"{book.slug}.svg"
        if not source.exists():
            return  # без обложки книга покажет заглушку из Book.get_cover()
        target = f"books/covers/{book.slug}.svg"
        if not default_storage.exists(target):
            with source.open("rb") as f:
                default_storage.save(target, File(f))
        book.cover.name = target
        book.save(update_fields=["cover"])

    def _load_users(self, password):
        users = []
        for data in USERS:
            data = data.copy()
            username = data.pop("username")
            user, created = User.objects.get_or_create(username=username, defaults=data)
            if created:
                user.set_password(password)
                user.save()
            users.append(user)
        return users

    def _load_reviews(self, users, rnd):
        books = list(Book.objects.order_by("id"))
        created = 0
        for user in users:
            for book in rnd.sample(books, k=min(12, len(books))):
                rating = rnd.choice([5, 5, 4, 4, 3])
                _, is_new = Review.objects.get_or_create(
                    user=user,
                    book=book,
                    defaults={
                        "rating": rating,
                        "text": rnd.choice(REVIEW_TEXTS[rating]),
                    },
                )
                created += is_new
        return created
