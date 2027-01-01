from django.contrib import admin
from django.urls import path, include
from core.pages import page
urlpatterns = [path("admin/", admin.site.urls), path("api/", include("core.urls")), path("api/", include("bookings.urls")),
    path("privacy", page, {"template": "privacy.html"}), path("terms", page, {"template": "terms.html"}),
    path("delete-account", page, {"template": "delete.html"}),
    path("refund-policy", page, {"template": "refund.html"}),
    path("community-guidelines", page, {"template": "guidelines.html"}),
    path("contact", page, {"template": "contact.html"})]
