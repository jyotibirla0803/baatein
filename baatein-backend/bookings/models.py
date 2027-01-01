from django.conf import settings
from django.db import models

class Slot(models.Model):
    """A daily time a host offers for monthly hire."""
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="slots")
    start = models.TimeField()
    minutes = models.PositiveSmallIntegerField()
    price = models.PositiveIntegerField()  # rupees for 30 days
    active = models.BooleanField(default=True)

class Booking(models.Model):
    slot = models.ForeignKey(Slot, on_delete=models.PROTECT, related_name="bookings")
    caller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings")
    price = models.PositiveIntegerField()
    first_day = models.DateField()
    settled = models.PositiveSmallIntegerField(default=0)  # days paid out or refunded
    closed = models.BooleanField(default=False)
    reminded_on = models.DateField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["slot"], condition=models.Q(closed=False),
            name="one_open_booking_per_slot")]
