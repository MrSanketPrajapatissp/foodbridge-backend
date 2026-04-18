from .base import *

# Import local settings early so GDAL paths are added before GIS initialization
try:
    from .local_settings import *
    print("Successfully imported local_settings.py")
except ImportError:
    print("Could not import local_settings.py")

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Disable password validation in development
AUTH_PASSWORD_VALIDATORS = []

# Use console backend for emails
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Use local media directory
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = env('MEDIA_URL', default='/media/')

CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

CORS_ALLOW_METHODS = [
    "DELETE",
    "GET",
    "OPTIONS",
    "PATCH",
    "POST",
    "PUT",
]

CORS_EXPOSE_HEADERS = [
    "Content-Type",
    "Authorization",
]