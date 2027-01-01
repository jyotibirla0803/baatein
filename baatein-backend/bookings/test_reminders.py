from datetime import date, timedelta
from unittest.mock import patch
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from core.models import User
from . import logic
from .models import Booking, Slot

class Reminders(APITestCase):
    def test_both_reminded_once(self):
        d = date(1995, 1, 1)
        c = User.objects.create_user("c", role="caller", dob=d)
        h = User.objects.create_user("h", role="host", dob=d)
        soon = timezone.localtime() + timedelta(minutes=5)
        slot = Slot.objects.create(host=h, start=soon.time(), minutes=15, price=300)
        Booking.objects.create(slot=slot, caller=c, price=300, first_day=soon.date())
        with patch("core.push.notify") as notify:
            logic.remind_all()
            logic.remind_all()
        self.assertEqual(notify.call_count, 2)

    @override_settings(RAZORPAY_KEY_ID="k", RAZORPAY_KEY_SECRET="s")
    def test_exact_top_up_amount(self):
        self.client.force_authenticate(User.objects.create_user("c", role="caller"))
        with patch("core.payments.create_order", return_value="order_1"):
            self.assertEqual(self.client.post("/api/wallet/order", {"amount": 840}).data["amount"], 84000)
            for bad in (10, 20000, "abc"):
                self.assertEqual(self.client.post("/api/wallet/order", {"amount": bad}).status_code, 400)
