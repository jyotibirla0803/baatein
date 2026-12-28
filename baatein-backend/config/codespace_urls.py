"""Codespaces only: serve the browser build of the app next to the API."""
from django.conf import settings
from django.urls import re_path
from django.views.static import serve
from .urls import urlpatterns as base

WEB = settings.BASE_DIR / "webapp"
urlpatterns = base + [
    re_path(r"^$", serve, {"document_root": WEB, "path": "index.html"}),
    re_path(r"^(?P<path>(_expo|assets)/.*)$", serve, {"document_root": WEB}),
]
