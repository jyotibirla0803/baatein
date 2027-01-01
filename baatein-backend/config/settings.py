import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("DEBUG", "0") == "1"
SECRET_KEY = os.getenv("SECRET_KEY") or ("dev-only-key" if DEBUG else None)
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
INSTALLED_APPS = ["django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "rest_framework", "rest_framework.authtoken", "core", "bookings.apps.BookingsConfig"]
MIDDLEWARE = ["django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware", "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware", "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware"]
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request",
    "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages"]}}]
ROOT_URLCONF = "config.urls"
if os.getenv("POSTGRES_HOST"):
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ["POSTGRES_HOST"], "NAME": os.getenv("POSTGRES_DB", "baatein"),
        "USER": os.getenv("POSTGRES_USER", "baatein"), "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "CONN_MAX_AGE": 60, "CONN_HEALTH_CHECKS": True}}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
if os.getenv("REDIS_URL"):
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.environ["REDIS_URL"]}}
AUTH_USER_MODEL = "core.User"
STATIC_URL = "static/"
USE_TZ = True
TIME_ZONE = "Asia/Kolkata"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["core.seen.SeenTokenAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_THROTTLE_RATES": {"otp": "5/hour"},
    "NUM_PROXIES": 1}  # Caddy, so limits use the real client address
RATES = {"chat": 5, "call": 10}  # rupees per started minute
HOST_SHARE_PERCENT = 50
MIN_WITHDRAWAL = 100
RING_SECONDS = 60
LIVEKIT_URL = os.getenv("LIVEKIT_URL", "")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY", "")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET", "")
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
MSG91_AUTH_KEY = os.getenv("MSG91_AUTH_KEY", "")
MSG91_TEMPLATE_ID = os.getenv("MSG91_TEMPLATE_ID", "")
OTP_PER_NUMBER_PER_DAY = 5
FIREBASE_CREDENTIALS = os.getenv("FIREBASE_CREDENTIALS", "")
MEDIA_ROOT = os.getenv("MEDIA_ROOT", BASE_DIR / "private_media")  # never serve publicly
LEGAL = {"business": os.getenv("BUSINESS_NAME", "[Your registered business name]"),
    "email": os.getenv("SUPPORT_EMAIL", "[support email]"),
    "officer": os.getenv("GRIEVANCE_OFFICER", "[grievance officer name]")}
APP_LATEST_VERSION = os.getenv("APP_LATEST_VERSION", "")
APP_STORE_URL = os.getenv("APP_STORE_URL", "")
APP_FORCE_UPDATE = os.getenv("APP_FORCE_UPDATE", "0") == "1"
STATIC_ROOT = BASE_DIR / "staticfiles"
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600  # raise once HTTPS is proven
    CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in ALLOWED_HOSTS]
CATEGORIES = ["Friendship", "Relationship", "Marriage", "Confidence", "Career"]
BONUS_PERCENT = int(os.getenv("BONUS_PERCENT", "0"))  # recharge cashback; 0 hides the banner
CONNECT_SECONDS = 45  # accepted call with no two-way audio ends free
DROP_SECONDS = 30  # one side gone from a call
CHAT_IDLE_SECONDS = 45  # one side stopped polling a chat
