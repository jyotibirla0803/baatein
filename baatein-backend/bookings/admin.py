from django.contrib import admin
from .models import Booking, Slot

@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    list_display = ["host", "start", "minutes", "price", "active"]

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["caller", "slot", "price", "first_day", "settled", "closed"]
    readonly_fields = ["slot", "caller", "price", "first_day", "settled"]
