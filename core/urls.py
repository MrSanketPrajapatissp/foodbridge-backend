from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('apps.accounts.urls')),
    path('api/donations/', include('apps.donations.urls')),
    path('api/verifications/', include('apps.verifications.urls')),
    path('api/photos/upload/', include('apps.verifications.urls_photos')),
    path('api/admin/organizations/', include('apps.accounts.urls_admin')), # Mapped separately or via accounts.urls
    path('api/health/', include('apps.accounts.urls_health')), # Moved to accounts to avoid creating extra app
    # Swagger docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/docs/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
