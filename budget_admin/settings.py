"""Local Django admin settings. Budget account data stays in its original SQLite files."""
import os
from pathlib import Path

from django.core.management.utils import get_random_secret_key

ROOT = Path(__file__).resolve().parents[1]
BUDGET_DB = Path(os.environ.get('BUDGET_DB', ROOT / 'data' / 'budget.sqlite3')).resolve()
BUDGET_USERS_DB = BUDGET_DB.with_name('users.sqlite3')
SECRET_KEY = os.environ.get('BUDGET_ADMIN_SECRET_KEY') or get_random_secret_key()
DEBUG = False
ALLOWED_HOSTS = ['localhost', '127.0.0.1']
ROOT_URLCONF = 'budget_admin.urls'
INSTALLED_APPS = [
    'django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
    'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [ROOT / 'budget_admin' / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
    ]},
}]
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BUDGET_DB.with_name(BUDGET_DB.stem + '_admin.sqlite3')}}
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
SESSION_COOKIE_NAME = 'budget_admin_session'
SESSION_COOKIE_PATH = '/admin/'
SESSION_COOKIE_SAMESITE = 'Strict'
CSRF_COOKIE_NAME = 'budget_admin_csrf'
CSRF_COOKIE_PATH = '/admin/'
CSRF_COOKIE_SAMESITE = 'Strict'
LANGUAGE_CODE = 'ru'
TIME_ZONE = 'Asia/Almaty'
USE_TZ = True
STATIC_URL = '/admin-assets/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
