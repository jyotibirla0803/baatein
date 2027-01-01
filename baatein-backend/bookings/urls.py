from django.urls import path
from . import views as v
urlpatterns = [path("slots", v.slots), path("slots/<int:pk>/remove", v.remove_slot),
    path("bookings", v.bookings), path("bookings/<int:pk>/cancel", v.cancel),
    path("bookings/<int:pk>/call", v.call)]
