"""Monthly hire. The caller pays up front; the money is released one day at a time."""
import logging
from datetime import datetime, timedelta
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from core.models import Session, User
from core import push, services
from .models import Booking, Slot

DAYS = 30
REMIND_MINUTES = 10

def window(booking, day):
    """Start and end of the booked slot on day 0..29."""
    start = timezone.make_aware(datetime.combine(booking.first_day + timedelta(days=day), booking.slot.start))
    return start, start + timedelta(minutes=booking.slot.minutes)

def current_day(booking, now=None):
    now = now or timezone.now()
    day = (timezone.localdate(now) - booking.first_day).days
    if 0 <= day < DAYS:
        start, end = window(booking, day)
        if start <= now < end:
            return day
    return None

@transaction.atomic
def book(caller, slot_id):
    slot = Slot.objects.select_for_update().filter(pk=slot_id, active=True, host__is_active=True,
        host__verified=True, host__age_confirmed=True).first()
    if caller.role != "caller" or not slot:
        raise ValidationError("This slot is not available.")
    if Booking.objects.filter(slot=slot, closed=False).exists():
        raise ValidationError("Someone has already booked this slot.")
    if slot.host.blocked.filter(pk=caller.pk).exists() or caller.blocked.filter(pk=slot.host_id).exists():
        raise ValidationError("This slot is not available.")
    now = timezone.localtime()
    first = now.date() if slot.start > now.time() else now.date() + timedelta(days=1)
    booking = Booking.objects.create(slot=slot, caller=caller, price=slot.price, first_day=first)
    services.move(caller, -slot.price, f"booking #{booking.pk}")
    return booking

def _day(booking, day):
    """Pay the host for one day, or refund it if the caller tried and was never connected."""
    start, end = window(booking, day)
    tries = Session.objects.filter(caller=booking.caller_id, host=booking.slot.host_id, rate=0,
        started__gte=start, started__lt=end)
    share = booking.price // DAYS
    if tries.exists() and not tries.filter(connected__isnull=False).exists():
        services.move(booking.caller, share, f"refund booking #{booking.pk}")
    else:
        services.move(booking.slot.host, share * settings.HOST_SHARE_PERCENT // 100, f"earning booking #{booking.pk}")

@transaction.atomic
def settle(booking_id, cancel=False):
    b = Booking.objects.select_for_update().select_related("slot__host", "caller").get(pk=booking_id)
    if b.closed:
        return b
    now = timezone.now()
    blocked = (b.slot.host.blocked.filter(pk=b.caller_id).exists()
               or b.caller.blocked.filter(pk=b.slot.host_id).exists())
    cancel = cancel or blocked or not b.slot.host.is_active or not b.caller.is_active
    while b.settled < DAYS:
        start, end = window(b, b.settled)
        used = cancel and start <= now and Session.objects.filter(caller=b.caller_id, host=b.slot.host_id,
            rate=0, connected__isnull=False, started__gte=start, started__lt=end).exists()
        open_call = Session.objects.filter(caller=b.caller_id, host=b.slot.host_id, rate=0, ended=None).exists()
        if not ((end <= now and not open_call) or used):
            break
        _day(b, b.settled)
        b.settled += 1
    if cancel and b.settled < DAYS:
        services.move(b.caller, b.price // DAYS * (DAYS - b.settled), f"refund booking #{b.pk}")
    b.closed = cancel or b.settled >= DAYS
    b.save(update_fields=["settled", "closed"])
    return b

def remind_all():
    """Tell both people shortly before a booked time, once per day."""
    now = timezone.now()
    for b in Booking.objects.filter(closed=False).select_related("slot__host", "caller"):
        today = (timezone.localdate(now) - b.first_day).days
        for day in (today, today + 1):  # a slot just after midnight is announced the evening before
            if not 0 <= day < DAYS:
                continue
            start, _ = window(b, day)
            if not start - timedelta(minutes=REMIND_MINUTES) <= now < start:
                continue
            date = b.first_day + timedelta(days=day)
            fresh = Booking.objects.filter(pk=b.pk).exclude(reminded_on=date).update(reminded_on=date)
            if fresh:
                at = b.slot.start.strftime("%H:%M")
                for user in (b.caller, b.slot.host):
                    push.notify(user, "Your booked time is coming", f"It starts at {at}. Open Baatein.",
                        REMIND_MINUTES * 60)

def settle_all():
    for pk in Booking.objects.filter(closed=False).values_list("pk", flat=True):
        try:
            settle(pk)
        except Exception:  # one bad booking must not stop the rest
            logging.getLogger(__name__).exception("settle failed for booking %s", pk)

@transaction.atomic
def start_call(caller, booking_id):
    """A call inside the booked time: already paid, so no per-minute charge."""
    b = Booking.objects.select_related("slot").filter(pk=booking_id, caller=caller, closed=False).first()
    day = current_day(b) if b else None
    if day is None:
        raise ValidationError("You can call only during your booked time.")
    User.objects.select_for_update().get(pk=caller.pk)
    if Session.objects.filter(caller=caller, ended=None).exists():
        raise ValidationError("End your current session first.")
    host = b.slot.host_id
    if not User.objects.filter(pk=host, is_active=True, busy=False).update(busy=True):
        raise ValidationError("Your host is busy. Try again in a moment.")
    left = int((window(b, day)[1] - timezone.now()).total_seconds() // 60)
    session = Session.objects.create(caller=caller, host_id=host, kind="call", rate=0, max_minutes=max(1, left))
    transaction.on_commit(lambda: push.ring(session))
    return session
