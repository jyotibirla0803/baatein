from django.contrib import admin
from django.urls import path, include
from core.pages import page
urlpatterns = [path("admin/", admin.site.urls), path("api/", include("core.urls")),
    path("privacy", page, {"template": "privacy.html"}), path("terms", page, {"template": "terms.html"}),
    path("delete-account", page, {"template": "delete.html"})]
