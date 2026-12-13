"""Django sozlamalari.

Barcha maxfiy qiymatlar va provayder tanlovlari muhit o'zgaruvchilaridan olinadi
(qarang: ../.env.example). Kalitlarsiz ham loyiha "fake" provayderlar bilan to'liq
ishlaydi — testlar va lokal ishga tushirish uchun.
"""

import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BASE_DIR.parent


def env(name: str, default: str = "") -> str:
    # Bo'sh qiymat (.env da "KEY=") standart qiymatni bildiradi
    return os.environ.get(name) or default


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value in (None, ""):
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    return int(value) if value not in (None, "") else default


def env_float(name: str, default: float) -> float:
    value = os.environ.get(name)
    return float(value) if value not in (None, "") else default


DEBUG = env_bool("DJANGO_DEBUG", True)
SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me")
if not DEBUG and SECRET_KEY.startswith("dev-only"):
    raise RuntimeError("DJANGO_SECRET_KEY production uchun o'rnatilmagan")

ALLOWED_HOSTS = [h.strip() for h in env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,backend").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",
    "drf_spectacular",
    "apps.accounts",
    "apps.content",
    "apps.practice",
    "apps.tutor",
    "apps.ops",
    "apps.exams",
    "apps.parents",
    "apps.billing",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Admin va API sahifalari uchun statik fayllar (alohida nginx shart emas)
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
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

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.parse(
        env("DATABASE_URL", f"sqlite:///{BASE_DIR / 'db.sqlite3'}"),
        conn_max_age=60,
    )
}

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Fayllar: lokalda disk, production'da S3'ga mos (MinIO) -----------------
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", str(BASE_DIR / "media")))
USE_S3 = env_bool("USE_S3", False)
if USE_S3:
    STORAGES = {
        "default": {"BACKEND": "storages.backends.s3.S3Storage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
    AWS_ACCESS_KEY_ID = env("S3_ACCESS_KEY")
    AWS_SECRET_ACCESS_KEY = env("S3_SECRET_KEY")
    AWS_STORAGE_BUCKET_NAME = env("S3_BUCKET", "ustoz")
    AWS_S3_ENDPOINT_URL = env("S3_ENDPOINT_URL", "http://minio:9000")
    AWS_S3_CUSTOM_DOMAIN = env("S3_PUBLIC_DOMAIN") or None
    AWS_S3_URL_PROTOCOL = env("S3_URL_PROTOCOL", "http:")
    AWS_QUERYSTRING_AUTH = True
    AWS_DEFAULT_ACL = None

# --- DRF -------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": [],
    "DEFAULT_THROTTLE_RATES": {"login": env("LOGIN_THROTTLE", "20/min")},
}
SPECTACULAR_SETTINGS = {"TITLE": "AI ingliz tili ustozi API", "VERSION": "1.0.0"}

CORS_ALLOWED_ORIGINS = [o.strip() for o in env("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()]

# --- Celery ----------------------------------------------------------------
CELERY_BROKER_URL = env("REDIS_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = None
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", False)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_TIMEZONE = TIME_ZONE

# --- AI provayderlari (almashtiriladigan) ----------------------------------
# "fake" — kalitsiz, deterministik; testlar va demo uchun.
LLM_PROVIDER = env("LLM_PROVIDER", "fake")  # fake | anthropic
STT_PROVIDER = env("STT_PROVIDER", "fake")  # fake | openai
TTS_PROVIDER = env("TTS_PROVIDER", "fake")  # fake | openai_compatible

ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY")
ANTHROPIC_BASE_URL = env("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
ANTHROPIC_MODEL = env("ANTHROPIC_MODEL", "claude-haiku-5-5")
ANTHROPIC_MODEL_STRONG = env("ANTHROPIC_MODEL_STRONG", "claude-sonnet-5-5")
# Writing/speaking bahosini kuchli modelga o'tkazish (2-haftadagi solishtirishdan keyin)
USE_STRONG_MODEL_FOR_WRITING = env_bool("USE_STRONG_MODEL_FOR_WRITING", False)

OPENAI_API_KEY = env("OPENAI_API_KEY")
OPENAI_BASE_URL = env("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_STT_MODEL = env("OPENAI_STT_MODEL", "gpt-transcribe")

# TTS: OpenAI'ga mos /audio/speech endpointi bor istalgan provayder.
# DIQQAT: gpt-4o-mini-tts 2027-01-06 da o'chiriladi — uni tanlamang.
TTS_BASE_URL = env("TTS_BASE_URL", "https://api.openai.com/v1")
TTS_API_KEY = env("TTS_API_KEY")
TTS_MODEL = env("TTS_MODEL", "")
TTS_FORMAT = env("TTS_FORMAT", "mp3")
TTS_VOICES = {
    "hazilkash": env("TTS_VOICE_HAZILKASH", "alloy"),
    "qattiqqol": env("TTS_VOICE_QATTIQQOL", "onyx"),
    "mehribon": env("TTS_VOICE_MEHRIBON", "nova"),
    "sarguzashtchi": env("TTS_VOICE_SARGUZASHTCHI", "fable"),
}

AI_HTTP_TIMEOUT = env_float("AI_HTTP_TIMEOUT", 60.0)

# Narxlar (USD). Provayder narxi o'zgarsa — muhit o'zgaruvchisi bilan yangilang.
AI_PRICES = {
    "llm_input_per_mtok": env_float("PRICE_LLM_INPUT_PER_MTOK", 0.10),
    "llm_output_per_mtok": env_float("PRICE_LLM_OUTPUT_PER_MTOK", 0.50),
    "llm_strong_input_per_mtok": env_float("PRICE_LLM_STRONG_INPUT_PER_MTOK", 2.0),
    "llm_strong_output_per_mtok": env_float("PRICE_LLM_STRONG_OUTPUT_PER_MTOK", 10.0),
    "stt_per_minute": env_float("PRICE_STT_PER_MINUTE", 0.0045),
    "tts_per_mchar": env_float("PRICE_TTS_PER_MCHAR", 15.0),
}
USD_TO_UZS = env_float("USD_TO_UZS", 12084)
# Bir o'quvchiga kunlik AI xarajati shu chegaradan oshsa ogohlantirish (so'm)
DAILY_COST_ALERT_UZS = env_float("DAILY_COST_ALERT_UZS", 1450)

# --- Kunlik limitlar (hujjatdagi raqamlar) ---------------------------------
DAILY_SPEAKING_SECONDS = env_int("DAILY_SPEAKING_SECONDS", 20 * 60)
DAILY_WRITING_TEXTS = env_int("DAILY_WRITING_TEXTS", 3)
DAILY_TUTOR_QUESTIONS = env_int("DAILY_TUTOR_QUESTIONS", 15)
MAX_RECORDING_SECONDS = env_int("MAX_RECORDING_SECONDS", 30)
MAX_TUTOR_QUESTION_CHARS = 300
# Speaking limitiga ustoz ovozini ham qo'shish (ochiq qaror, standart: yo'q)
COUNT_TUTOR_AUDIO_IN_LIMIT = env_bool("COUNT_TUTOR_AUDIO_IN_LIMIT", False)

# Ota-ona roziligisiz AI mashqlarni bloklash
REQUIRE_AI_CONSENT = env_bool("REQUIRE_AI_CONSENT", True)
CONSENT_TEXT_VERSION = env("CONSENT_TEXT_VERSION", "draft-v1")

# --- Telegram (ota-ona hisoboti) -------------------------------------------
TELEGRAM_PROVIDER = env("TELEGRAM_PROVIDER", "fake")  # fake | bot_api
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME", "ustoz_demo_bot")
TELEGRAM_WEBHOOK_SECRET = env("TELEGRAM_WEBHOOK_SECRET", "dev-webhook-secret")

# --- To'lov (3-oy) ----------------------------------------------------------
PAYMENT_PROVIDER = env("PAYMENT_PROVIDER", "fake")  # fake (to'lov tizimi hali tanlanmagan)

FRONTEND_URL = env("FRONTEND_URL", "http://localhost:3000")
CONTENT_DIR = Path(env("CONTENT_DIR", str(REPO_DIR / "content")))
PROMPTS_DIR = BASE_DIR / "prompts"

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = env_int("SECURE_HSTS_SECONDS", 3600)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}

# Claude: baholash va izohlar uchun effort darajasi (low — arzon va tez)
ANTHROPIC_EFFORT = env("ANTHROPIC_EFFORT", "low")
