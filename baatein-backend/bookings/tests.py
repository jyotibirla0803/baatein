from datetime import date, time, timedelta
from django.utils import timezone
from rest_framework.test import APITestCase
from core.models import Entry, Session, User
from core import services
from . import logic
from .models import Booking, Slot

class Hire(APITestCase):
    def setUp(self):
        d = date(1995, 1, 1)
        self.c = User.objects.create_user("c", role="caller", dob=d, balance=1000)
        self.h = User.objects.create_user("h", role="host", dob=d, verified=True, age_confirmed=True, online=True)
        self.slot = Slot.objects.create(host=self.h, start=time(0, 0), minutes=1, price=600)
        self.client.force_authenticate(self.c)

    def book(self):
        self.assertEqual(self.client.post("/api/bookings", {"slot": self.slot.pk}).status_code, 200)
        return Booking.objects.get()

    def in_slot(self, b):
        now = timezone.localtime()
        b.first_day = now.date()
        b.save()
        Slot.objects.filter(pk=self.slot.pk).update(start=now.time().replace(second=0, microsecond=0)
            if now.hour < 23 else time(23, 0), minutes=60)

    def balances(self):
        self.c.refresh_from_db(); self.h.refresh_from_db()
        return self.c.balance, self.h.balance

    def test_only_one_booking_and_slot_hidden(self):
        self.book()
        self.assertEqual(self.balances(), (400, 0))
        self.assertEqual(self.client.get("/api/slots").data, [])
        other = User.objects.create_user("o", role="caller", dob=date(1995, 1, 1), balance=1000)
        self.client.force_authenticate(other)
        self.assertEqual(self.client.post("/api/bookings", {"slot": self.slot.pk}).status_code, 400)

    def test_days_pay_host_and_cancel_refunds_rest(self):
        b = self.book()
        Booking.objects.filter(pk=b.pk).update(first_day=timezone.localdate() - timedelta(days=2))
        logic.settle(b.pk)
        self.assertEqual(self.balances(), (400, 30))  # three slot times have passed
        self.client.post(f"/api/bookings/{b.pk}/cancel")
        self.assertEqual(self.balances(), (400 + 20 * 27, 30))

    def test_unanswered_day_is_refunded(self):
        b = self.book()
        Booking.objects.filter(pk=b.pk).update(first_day=timezone.localdate() - timedelta(days=1))
        b.refresh_from_db()
        start, _ = logic.window(b, 0)
        s = Session.objects.create(caller=self.c, host=self.h, kind="call", rate=0, max_minutes=30, ended=start)
        Session.objects.filter(pk=s.pk).update(started=start)
        logic.settle(b.pk)
        self.assertEqual(self.balances(), (420, 10))  # yesterday refunded, today paid

    def test_booked_call_is_free_and_blocks_others(self):
        b = self.book()
        self.in_slot(b)
        other = User.objects.create_user("o", role="caller", dob=date(1995, 1, 1), balance=1000)
        self.client.force_authenticate(other)
        self.assertEqual(self.client.post("/api/sessions", {"host": self.h.pk, "kind": "call"}).status_code, 400)
        self.h.refresh_from_db()
        self.assertFalse(self.h.busy)
        self.client.force_authenticate(self.c)
        res = self.client.post(f"/api/bookings/{b.pk}/call")
        self.assertEqual((res.status_code, res.data["rate"]), (201, 0))
        session = Session.objects.get(pk=res.data["id"])
        services.accept(session, self.h)
        services.end(session)
        self.assertEqual(self.balances(), (400, 0))
        self.assertFalse(Entry.objects.filter(amount=0).exists())

    def test_host_slot_rules(self):
        self.client.force_authenticate(self.h)
        bad = {"start": "00:00", "minutes": 30, "price": 600}
        self.assertEqual(self.client.post("/api/slots", bad).status_code, 400)
        good = {"start": "19:30", "minutes": 30, "price": 900}
        self.assertEqual(len(self.client.post("/api/slots", good).data), 2)
