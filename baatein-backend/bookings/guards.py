from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from core.models import Entry, Session
from .models import Booking

@receiver(pre_save, sender=Session)
def keep_booked_time_free(sender, instance, **kwargs):
    """Per-minute sessions must not use, or run into, a host’s booked time."""
    if instance.pk or not instance.rate:
        return
    from .logic import DAYS, window
    now = timezone.now()
    today = timezone.localdate(now)
    for b in Booking.objects.filter(slot__host=instance.host_id, closed=False).select_related("slot"):
        first = (today - b.first_day).days
        for day in (first, first + 1):
            if not 0 <= day < DAYS:
                continue
            start, end = window(b, day)
            if start <= now < end:
                raise ValidationError("This host is booked at this time.")
            if now < start:
                free = max(1, int((start - now).total_seconds() // 60))
                instance.max_minutes = min(instance.max_minutes, free)

@receiver(post_save, sender=Entry)
def drop_empty_entries(sender, instance, **kwargs):
    if instance.amount == 0:  # booked calls cost nothing per minute
        instance.delete()
