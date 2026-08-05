import os
from datetime import timedelta
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "changeme-secret-key")
DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() in {"1", "true", "yes"}
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "*").split(",")
PUBLIC_TENANT_NAME = os.getenv("PUBLIC_TENANT_NAME", "Public")
PUBLIC_TENANT_DOMAINS = os.getenv(
    "PUBLIC_TENANT_DOMAINS", "localhost,localhost:8000,127.0.0.1,127.0.0.1:8000"
).split(",")

# Onboarding self-service: domínio-base sob o qual cada novo escritório
# recebe um subdomínio (ex.: TENANT_BASE_DOMAIN=meuerp.com -> acme.meuerp.com).
# Em dev, o padrão "localhost" funciona com subdomínios tipo acme.localhost.
TENANT_BASE_DOMAIN = os.getenv("TENANT_BASE_DOMAIN", "localhost")
TENANT_TRIAL_DAYS = int(os.getenv("TENANT_TRIAL_DAYS", 14))

SHARED_APPS = [
    "django_tenants",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "erp_saas.apps.tenants",
    # users precisa estar em SHARED_APPS: apps do schema público (ex.:
    # django.contrib.admin/LogEntry) têm FK para AUTH_USER_MODEL, então a
    # tabela de usuários precisa existir no schema público. Isolamento
    # entre tenants é feito via coluna tenant_id (ver users/models.py).
    "erp_saas.apps.users",
]

TENANT_APPS = [
    "erp_saas.apps.projects",
    "erp_saas.apps.documents",
    "erp_saas.apps.budgets",
    "erp_saas.apps.invoices",
    "erp_saas.apps.timesheets",
    "erp_saas.apps.audit",
]

INSTALLED_APPS = SHARED_APPS + TENANT_APPS

TENANT_MODEL = "tenants.Client"
TENANT_DOMAIN_MODEL = "tenants.Domain"

# User customizado (login por e-mail, papéis RBAC). Vive em TENANT_APPS,
# então cada schema de tenant tem sua própria tabela de usuários.
AUTH_USER_MODEL = "users.User"

# Ausente no projeto original: sem isso, validate_password() (usado no
# registro, no admin de usuários e no onboarding de tenant) não rejeitava
# nenhuma senha, por mais fraca que fosse.
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

MIDDLEWARE = [
    "erp_saas.apps.tenants.middleware.PublicFallbackTenantMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "erp_saas.apps.audit.middleware.CurrentUserMiddleware",
]

ROOT_URLCONF = "erp_saas.config.urls"
PUBLIC_SCHEMA_URLCONF = "erp_saas.config.urls_public"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgres://postgres:postgres@db:5432/erp_saas"
)
DATABASES = {
    "default": dj_database_url.config(
        default=DATABASE_URL,
        conn_max_age=600,
        engine="django_tenants.postgresql_backend",
    ),
}
DATABASE_ROUTERS = ("django_tenants.routers.TenantSyncRouter",)

CSRF_TRUSTED_ORIGINS = os.getenv(
    "CSRF_TRUSTED_ORIGINS", "http://localhost,http://127.0.0.1"
).split(",")

# Frontend (React/Vite) roda em origem separada (ex.: http://localhost:5173
# ou http://<tenant>.localhost:5173) e consome esta API via JWT no header
# Authorization — não usa cookies, então CORS_ALLOW_CREDENTIALS não é
# necessário. O regex cobre qualquer subdomínio de tenant em dev.
CORS_ALLOWED_ORIGINS = os.getenv(
    "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")
CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^http://[\w-]+\.localhost:5173$",
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# Storage de documentos (DMS). Se AWS_STORAGE_BUCKET_NAME estiver definido,
# usa um backend S3-compatível (MinIO em dev, AWS S3 em produção — a troca
# entre os dois é só configuração de ambiente, sem mudança de código).
# Caso contrário, cai para o filesystem local (útil para rodar sem
# Docker/MinIO, ex.: testes rápidos).
AWS_STORAGE_BUCKET_NAME = os.getenv("AWS_STORAGE_BUCKET_NAME")

if AWS_STORAGE_BUCKET_NAME:
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    AWS_S3_ENDPOINT_URL = os.getenv("AWS_S3_ENDPOINT_URL") or None
    AWS_S3_REGION_NAME = os.getenv("AWS_S3_REGION_NAME", "us-east-1")
    AWS_S3_ADDRESSING_STYLE = "path"
    AWS_S3_FILE_OVERWRITE = False
    AWS_DEFAULT_ACL = None
    AWS_QUERYSTRING_AUTH = True  # URLs assinadas e com expiração (arquivos privados)
    AWS_QUERYSTRING_EXPIRE = 3600

    STORAGES = {
        "default": {"BACKEND": "storages.backends.s3.S3Storage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
else:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }

# Limite de tamanho de upload (arquivos técnicos como DWG/RVT/IFC podem ser
# grandes). Ajustável via env; padrão 200 MB.
DATA_UPLOAD_MAX_MEMORY_SIZE = int(os.getenv("MAX_UPLOAD_SIZE_BYTES", 200 * 1024 * 1024))
FILE_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024  # acima disso, grava em disco temporário

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

# Celery configuration
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", CELERY_BROKER_URL)
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

# Stripe Billing (modo teste). Se STRIPE_API_KEY não estiver definido, a
# integração é automaticamente desabilitada (ver invoices/services.py) —
# faturas continuam funcionando localmente, só não sincronizam com o Stripe.
STRIPE_API_KEY = os.getenv("STRIPE_API_KEY", "")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

# E-mail (convite de usuário + "esqueci minha senha", ver users/services.py).
# Backend padrão é o "console" — em dev, o e-mail (incluindo o link) é só
# impresso no log do runserver, sem precisar de SMTP configurado. Em prod,
# apontar EMAIL_BACKEND para smtp e preencher EMAIL_HOST/EMAIL_HOST_USER/etc.
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() in {"1", "true", "yes"}
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "no-reply@saas-erp.local")

# Usados para montar o link de definição/redefinição de senha, que aponta
# pro frontend (SPA), não pra API — mesmo subdomínio da requisição atual,
# porta/protocolo do frontend (ver users/services.py).
FRONTEND_PROTOCOL = os.getenv("FRONTEND_PROTOCOL", "http")
FRONTEND_PORT = os.getenv("FRONTEND_PORT", "5173")
