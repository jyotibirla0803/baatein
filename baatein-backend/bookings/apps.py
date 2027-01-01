from django.apps import AppConfig

class BookingsConfig(AppConfig):
    name = "bookings"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from . import guards  # noqa: F401  (connects signals)
