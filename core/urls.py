"""Root URL configuration: routes /admin/ and every app API under /api/."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('auth_app.api.urls')),
    path('api/', include('profile_app.api.urls')),
    path('api/', include('offer_app.api.urls')),
    path('api/', include('order_app.api.urls')),
    path('api/', include('review_app.api.urls')),
    path('api/', include('base_info_app.api.urls')),
]

if settings.DEBUG:  # pragma: no cover
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT
    )