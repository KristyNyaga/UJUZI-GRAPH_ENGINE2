"""
Ujuzi Graph — unified Django settings (cv_pipeline + recommender apps).
"""
from __future__ import annotations

import os
from pathlib import Path

from django.contrib.messages import constants as message_constants

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "django-insecure-8d_(e)4e_&#j8na43-u#ovb0^+_@=!5&(zpr*jzu!!9*#!69sw",
)

DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "cv_pipeline.apps.CvPipelineConfig",
    "recommender",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "myproject.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "myproject.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("UJUZI_DB_NAME", "ujuzi_graph_db"),
        "USER": os.getenv("UJUZI_DB_USER", "postgres"),
        "PASSWORD": os.getenv("UJUZI_DB_PASSWORD", "adminpass"),
        "HOST": os.getenv("UJUZI_DB_HOST", "localhost"),
        "PORT": os.getenv("UJUZI_DB_PORT", "5432"),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "recommender:login"
LOGIN_REDIRECT_URL = "recommender:dashboard"
LOGOUT_REDIRECT_URL = "recommender:login"

MESSAGE_TAGS = {message_constants.ERROR: "danger"}

# ── CV pipeline (Component 1) ───────────────────────────────────────────────
APP_VERSION = "1.0.0"
WARMUP_ENABLED = os.getenv("UJUZI_WARMUP", "true").lower() not in ("0", "false", "no")
USE_PRESIDIO = os.getenv("UJUZI_USE_PRESIDIO", "true").lower() not in ("0", "false", "no")
EXTRACTION_MODE = os.getenv("UJUZI_EXTRACTION_MODE", "fast")
