"""Settings for a private GitHub Codespaces test server. Not for production."""
import os
from .settings import *

ALLOWED_HOSTS = ["*"]
USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
_domain = os.getenv("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN", "app.github.dev")
CSRF_TRUSTED_ORIGINS = [f"https://{os.getenv('CODESPACE_NAME', 'x')}-8000.{_domain}",
    "https://localhost:8000", "http://localhost:8000"]
ROOT_URLCONF = "config.codespace_urls"
