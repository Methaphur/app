"""
Django settings. Anything that differs between machines comes from the
environment; see .env.example in the repository root.
"""

import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent


def env_list(name):
    return [v.strip() for v in os.environ.get(name, '').split(',') if v.strip()]


# Off unless asked for. manage.py turns it on for local development.
DEBUG = os.environ.get('DJANGO_DEBUG') == '1'

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured('Set DJANGO_SECRET_KEY.')
    SECRET_KEY = 'insecure-key-for-local-development-only'

# With DEBUG on, Django already allows localhost.
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS')

# Where the Android app should find this server, such as http://10.0.0.5:8080.
# Empty means the address it used. When the server moves, set it to the new
# address: apps opened in the meantime switch over. See phase 4 in docs/agents.
APP_URL = os.environ.get('APP_URL', '').strip().rstrip('/')
# The newest Android app: its version code (0 for none), and where to get it.
APK_VERSION = int(os.environ.get('APK_VERSION') or 0)
APK_URL = os.environ.get('APK_URL') or '/downloads/niser-app.apk'


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'knox',
    'app',
    'archive',
    'careers',
    'clubs',
    'lnf',
    'listings',
    'notifications',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'app.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'app.wsgi.application'


# SQLite for local development, Postgres through DATABASE_URL in Docker.
DATABASES = {
    'default': dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=60,
    )
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


AUTH_USER_MODEL = 'app.User'

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
        'OPTIONS': {'user_attributes': ('email', 'name')},
    },
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['knox.auth.TokenAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    # nginx is the one proxy in front of Django, so rate limits see real IPs.
    'NUM_PROXIES': 1,
}

# The default, but Django needs to be told, for other models to refer to it.
KNOX_TOKEN_MODEL = 'knox.AuthToken'

# Stay logged in while the app is in use; log out after 90 days without it.
REST_KNOX = {
    'TOKEN_TTL': timedelta(days=90),
    'AUTO_REFRESH': True,
    'MIN_REFRESH_INTERVAL': 24 * 60 * 60,
}

# Rate limits are counted in the cache, which all server processes must share.
if os.environ.get('DATABASE_URL'):
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
            'LOCATION': 'django_cache',
        }
    }

# Who may sign up.
SIGNUP_EMAIL_DOMAIN = 'niser.ac.in'

# Without a mail server, emails are printed to the log.
EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
if EMAIL_HOST:
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT') or 465)
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
    EMAIL_USE_SSL = EMAIL_PORT == 465
    EMAIL_USE_TLS = EMAIL_PORT == 587
    EMAIL_TIMEOUT = 10
else:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = (
    os.environ.get('EMAIL_FROM') or os.environ.get('EMAIL_HOST_USER') or 'NISER App <noreply@localhost>'
)
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EMAIL_SUBJECT_PREFIX = '[NISER App] '

# Who hears about reports, and about things waiting for approval.
MANAGERS = [(email, email) for email in env_list('MODERATOR_EMAILS')]

# The Android app runs on its own origin. The website shares ours.
CORS_ALLOWED_ORIGINS = ['http://localhost']
CORS_URLS_REGEX = r'^/api/.*$'


LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True


# Built files. Safe to delete.
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Uploaded files. Never inside STATIC_ROOT, so that no build can delete them.
MEDIA_URL = '/media/'
MEDIA_ROOT = Path(os.environ.get('DJANGO_MEDIA_ROOT', BASE_DIR / 'media'))

# In production Django decides who gets a file, then nginx sends it.
NGINX_SENDS_FILES = not DEBUG
