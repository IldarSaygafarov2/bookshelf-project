from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.i18n import set_language  # Import for switcher
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from . import settings

api_docs_urlpatterns = [
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

urlpatterns = [
    path('admin/', admin.site.urls),

    path('i18n/', set_language, name='set_language'),
    path('api/', include('core.apps.api.urls'))
] + api_docs_urlpatterns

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
