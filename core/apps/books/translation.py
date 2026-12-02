from modeltranslation.translator import translator, TranslationOptions
from . import models


class CategoryTranslationOptions(TranslationOptions):
    fields = ['name']


class BookTranslationOptions(TranslationOptions):
    fields = ['name', 'description', 'author']

translator.register(models.Category, CategoryTranslationOptions)
translator.register(models.Book, BookTranslationOptions)