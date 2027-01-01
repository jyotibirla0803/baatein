from datetime import datetime, timedelta
from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from core.views import data
from . import logic
from .models import Booking, Slot

LENGTHS = (15, 30, 60)

def number(request, key):
    value = str(request.data.get(key, ""))
    if not value.isdigit():
        raise ValidationError(f"Enter a number for {key}.")
    return int(value)

def slot_data(s):
    end = datetime.combine(datetime.today(), s.start) + timedelta(minutes=s.minutes)
    return {"id": s.pk, "host": s.host.name or "Host", "avatar": s.host.avatar, "language": s.host.language,
        "start": s.start.strftime("%H:%M"), "end": end.strftime("%H:%M"), "price": s.price}

def booking_data(b):
    return {**slot_data(b.slot), "booking": b.pk, "price": b.price, "first_day": b.first_day,
        "days_left": logic.DAYS - b.settled, "now": logic.current_day(b) is not None}

@api_view(["GET", "POST"])
def slots(request):
    """Callers see free slots. Hosts see and add their own."""
    u = request.user
    if u.role != "host":
        if request.method == "POST":
            raise PermissionDenied("Only hosts can add slots.")
        free = (Slot.objects.filter(active=True, host__is_active=True, host__verified=True,
                host__age_confirmed=True).exclude(bookings__closed=False)
            .exclude(host__blocked=u).exclude(host__in=u.blocked.all())
            .select_related("host").order_by("host_id", "start")[:200])
        return Response([slot_data(s) for s in free])
    if request.method == "POST":
        if not (u.verified and u.age_confirmed):
            raise PermissionDenied("Waiting for approval.")
        try:
            start = datetime.strptime(str(request.data.get("start", "")), "%H:%M").time()
        except ValueError:
            raise ValidationError("Use HH:MM for the start time, such as 19:30.")
        minutes, price = number(request, "minutes"), number(request, "price")
        begin = start.hour * 60 + start.minute
        if minutes not in LENGTHS or begin + minutes > 24 * 60:
            raise ValidationError("Choose 15, 30 or 60 minutes, ending before midnight.")
        if not 300 <= price <= 15000 or price % 300:
            raise ValidationError("Set a monthly price from ₹300 to ₹15000, in steps of ₹300.")
        for s in u.slots.filter(active=True):
            other = s.start.hour * 60 + s.start.minute
            if begin < other + s.minutes and other < begin + minutes:
                raise ValidationError("This overlaps another of your slots.")
        Slot.objects.create(host=u, start=start, minutes=minutes, price=price)
    mine = []
    for s in u.slots.filter(active=True).select_related("host").order_by("start"):
        b = s.bookings.filter(closed=False).select_related("caller").first()
        mine.append({**slot_data(s), "booking": b.pk if b else None, "booked_by": (b.caller.name or "A caller") if b else None,
            "days_left": logic.DAYS - b.settled if b else None})
    return Response(mine)

@api_view(["POST"])
def remove_slot(request, pk):
    slot = get_object_or_404(Slot, pk=pk, host=request.user)
    slot.active = False  # a running booking still continues to its end
    slot.save(update_fields=["active"])
    return Response(status=204)

@api_view(["GET", "POST"])
def bookings(request):
    if request.method == "POST":
        try:
            logic.book(request.user, number(request, "slot"))
        except IntegrityError:
            raise ValidationError("Someone has already booked this slot.")
    q = Booking.objects.filter(caller=request.user, closed=False).select_related("slot__host")
    return Response([booking_data(b) for b in q])

@api_view(["POST"])
def cancel(request, pk):
    b = get_object_or_404(Booking, pk=pk, closed=False)
    if request.user.pk not in (b.caller_id, b.slot.host_id):
        raise PermissionDenied()
    logic.settle(pk, cancel=True)
    return Response(status=204)

@api_view(["POST"])
def call(request, pk):
    return Response(data(logic.start_call(request.user, pk)), status=201)
