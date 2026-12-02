from django.contrib import admin
from modeltranslation.admin import TranslationAdmin

from . import models


@admin.register(models.Category)
class CategoryAdmin(TranslationAdmin):
    list_display = ['id', 'name', 'slug', 'created_at']
    list_display_links = ['id', 'name']
    prepopulated_fields = {'slug': ('name_ru',)}
    list_filter = ['created_at']
    search_fields = ['name']


@admin.register(models.Book)
class BookAdmin(TranslationAdmin):
    list_display = ['id', 'name', 'slug',
                    'price', 'stock', 'category', 'author']
    list_display_links = ['id', 'name']
    prepopulated_fields = {'slug': ('name_ru',)}
    list_filter = ['category', 'author', 'created_at']
    search_fields = ['name_ru', 'description_ru']
    list_editable = ['category', 'author']


@admin.register(models.Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'book', 'rating', 'created_at']
    list_filter = ['user', 'book', 'rating', 'created_at']
    readonly_fields = ['rating', 'user', 'book']
