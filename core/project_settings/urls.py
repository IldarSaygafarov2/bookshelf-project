from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.i18n import set_language  # Import for switcher
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

from . import settings

urlpatterns = [
    path('admin/', admin.site.urls),

    path('i18n/', set_language, name='set_language'),
]

urlpatterns += i18n_patterns(
    path('', include('core.apps.books.urls')),
    path('users/', include('core.apps.users.urls')),
    path('cart/', include('core.apps.cart.urls')),
)

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL,
                          document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
