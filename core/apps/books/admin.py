from django.contrib import admin

from . import models


@admin.register(models.Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'slug', 'created_at']
    list_display_links = ['id', 'name']
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ['created_at']
    search_fields = ['name']


@admin.register(models.Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'slug',
                    'price', 'stock', 'category', 'author']
    list_display_links = ['id', 'name']
    prepopulated_fields = {'slug': ('name',)}
    list_filter = ['category', 'author', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['category', 'author']
