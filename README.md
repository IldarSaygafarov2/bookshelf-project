# BookShelf

Книжный интернет-магазин на Django: каталог с фильтрами, отзывы, корзина, оформление заказа, личный кабинет и REST API. Интерфейс на русском и узбекском.

**Стек:** Python 3.14, Django 6.1, Django REST Framework, PostgreSQL 16, Docker.

## Запуск с нуля

Нужны Docker и Docker Compose.

1. Склонировать проект и создать `.env` из примера:

   ```bash
   cp .env.example .env
   ```

   Для локального запуска достаточно таких значений:

   ```env
   SECRET_KEY=любая-длинная-строка
   DEBUG=True
   ALLOWED_HOSTS=127.0.0.1,localhost

   POSTGRES_DB=bookshelf
   POSTGRES_USER=bookshelf
   POSTGRES_PASSWORD=bookshelf
   POSTGRES_URL=postgres://bookshelf:bookshelf@bookshelf_pg:5432/bookshelf
   ```

2. Запустить контейнеры, применить миграции и загрузить тестовые данные:

   ```bash
   docker compose up -d --build
   docker compose exec web_app python manage.py migrate
   docker compose exec web_app python manage.py load_test_data
   ```

   `load_test_data` создаёт 5 категорий, 56 книг, 2 пользователей и отзывы. Повторный запуск ничего не дублирует.

3. Открыть:
   - сайт — http://127.0.0.1:8000/
   - документация API (Swagger) — http://127.0.0.1:8000/api/docs/
   - админка — http://127.0.0.1:8000/admin/

Тесты:

```bash
docker compose exec web_app python manage.py test
```

### Продакшен

Для сервера есть `docker-compose.prod.yml`: gunicorn вместо `runserver`, миграции и `collectstatic` выполняются при старте контейнера. Запросы принимает nginx на сервере, его конфиг лежит в `deploy/nginx/bookshelf.conf`. В нём нужно заменить домен и путь к проекту.

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml exec web_app python manage.py load_test_data
```

В `.env` на сервере: `DEBUG=False`, домен в `ALLOWED_HOSTS` и `CSRF_TRUSTED_ORIGINS`. После настройки SSL — `HTTPS=True`.

## Тестовые пользователи

| Логин   | Пароль           | Роль                                   |
|---------|------------------|----------------------------------------|
| `admin` | `BookShelf2026!` | администратор, доступ к `/admin/`      |
| `aziz`  | `BookShelf2026!` | покупатель                             |

Другой пароль можно задать при загрузке: `python manage.py load_test_data --password <пароль>`.
