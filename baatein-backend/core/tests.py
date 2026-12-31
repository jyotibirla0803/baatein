import tempfile
from django.core.files.uploadedfile import SimpleUploadedFile
import hashlib, hmac, json
from datetime import date, timedelta
from unittest.mock import patch
from django.core.cache import cache
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from .models import User, Session, Payment
from .services import expire, suspend
from .payments import credit

class Flow(APITestCase):
    def setUp(self):
        cache.clear()
        d = date(1995, 1, 1)
        self.c = User.objects.create_user("c", role="caller", dob=d, balance=100)
        self.h = User.objects.create_user("h", role="host", dob=d, verified=True, age_confirmed=True, online=True)
        self.client.force_authenticate(self.c)

    def start(self, kind="call"):
        return self.client.post("/api/sessions", {"host": self.h.pk, "kind": kind})

    def accept(self, sid):
        self.client.force_authenticate(self.h)
        self.assertEqual(self.client.post(f"/api/sessions/{sid}/accept").status_code, 200)
        self.client.force_authenticate(self.c)

    def test_unanswered_is_free_and_expires(self):
        sid = self.start().data["id"]
        self.assertEqual(self.client.post(f"/api/sessions/{sid}/accept").status_code, 400)
        Session.objects.filter(pk=sid).update(started=timezone.now() - timedelta(seconds=61))
        call_command("expire_sessions", verbosity=0)
        self.c.refresh_from_db(); self.h.refresh_from_db()
        self.assertEqual((self.c.balance, self.h.busy, self.h.online), (100, False, False))

    def test_job_ends_at_limit(self):
        sid = self.start().data["id"]
        self.accept(sid)
        self.assertEqual(expire(), 0)
        Session.objects.filter(pk=sid).update(connected=timezone.now() - timedelta(minutes=11))
        self.assertEqual(expire(), 1)
        self.c.refresh_from_db()
        self.assertEqual(self.c.balance, 0)

    def test_billing_once(self):
        sid = self.start().data["id"]
        self.accept(sid)
        Session.objects.filter(pk=sid).update(connected=timezone.now() - timedelta(seconds=90))
        for _ in range(2):
            self.assertEqual(self.client.post(f"/api/sessions/{sid}/end").data["cost"], 20)
        self.c.refresh_from_db(); self.h.refresh_from_db()
        self.assertEqual((self.c.balance, self.h.balance, self.h.busy), (80, 10, False))

    def test_never_overdraws(self):
        sid = self.start().data["id"]
        self.accept(sid)
        Session.objects.filter(pk=sid).update(connected=timezone.now() - timedelta(hours=2))
        self.client.post(f"/api/sessions/{sid}/end")
        self.c.refresh_from_db()
        self.assertEqual(self.c.balance, 0)

    def test_busy_and_blocked(self):
        sid = self.start("chat").data["id"]
        self.assertEqual(self.start().status_code, 400)
        self.client.post(f"/api/sessions/{sid}/report", {"reason": "rude"})
        self.assertEqual(self.client.get("/api/hosts").data, [])

    def test_outsider_cannot_read(self):
        sid = self.start("chat").data["id"]
        self.client.force_authenticate(User.objects.create_user("x"))
        self.assertEqual(self.client.get(f"/api/sessions/{sid}/messages").status_code, 404)

    @override_settings(DEBUG=True)
    def test_signup_age(self):
        self.client.force_authenticate(None)
        code = self.client.post("/api/otp/send", {"phone": "9876543210"}).data["dev_code"]
        body = {"phone": "9876543210", "code": code, "dob": "2015-01-01"}
        self.assertEqual(self.client.post("/api/otp/verify", body).status_code, 400)
        body["dob"] = "1990-01-01"
        body["consent"] = True
        self.assertIn("token", self.client.post("/api/otp/verify", body).data)

    @override_settings(DEBUG=True)
    def test_login_identifies_existing_user(self):
        self.client.force_authenticate(None)
        User.objects.create_user("9876543210", phone="9876543210")
        response = self.client.post("/api/otp/send", {"phone": "9876543210"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["existing"])

    def test_app_config_and_public_pages(self):
        response = self.client.get("/api/app/config")
        self.assertEqual(response.status_code, 200)
        self.assertIn("latest_version", response.data)
        for path in ("privacy", "terms", "refund-policy", "community-guidelines", "contact", "delete-account"):
            self.assertEqual(self.client.get(f"/{path}").status_code, 200)

    @override_settings(LIVEKIT_URL="wss://x", LIVEKIT_API_KEY="k", LIVEKIT_API_SECRET="s" * 32)
    def test_audio_only_for_live_participants(self):
        sid = self.start().data["id"]
        url = f"/api/sessions/{sid}/audio"
        self.assertEqual(self.client.post(url).status_code, 400)
        with patch("core.audio.create"):
            self.accept(sid)
        self.assertIn("token", self.client.post(url).data)
        self.client.force_authenticate(User.objects.create_user("y"))
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_authenticate(self.c)
        with patch("core.audio.close") as close, patch("core.audio.create"), self.captureOnCommitCallbacks(execute=True):
            self.client.post(f"/api/sessions/{sid}/end")
        close.assert_called_once()
        self.assertEqual(self.client.post(url).status_code, 400)

    @override_settings(RAZORPAY_KEY_SECRET="ks", RAZORPAY_WEBHOOK_SECRET="ws")
    def test_payment_credits_once(self):
        Payment.objects.create(user=self.c, order_id="order_1", amount=50)
        info = {"id": "pay_1", "order_id": "order_1", "amount": 5000, "currency": "INR", "status": "captured"}
        sign = lambda key, msg: hmac.new(key, msg, hashlib.sha256).hexdigest()
        body = {"razorpay_order_id": "order_1", "razorpay_payment_id": "pay_1", "razorpay_signature": "bad"}
        self.assertEqual(self.client.post("/api/wallet/verify", body).status_code, 400)
        body["razorpay_signature"] = sign(b"ks", b"order_1|pay_1")
        raw = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": info}}})
        with patch("core.payments.fetch_payment", return_value=info):
            self.assertTrue(self.client.post("/api/wallet/verify", body).data["credited"])
        for signature, status in ((sign(b"ws", raw.encode()), 200), ("bad", 400)):
            res = self.client.post("/api/razorpay/webhook", raw, content_type="application/json",
                HTTP_X_RAZORPAY_SIGNATURE=signature)
            self.assertEqual(res.status_code, status)
        self.c.refresh_from_db()
        self.assertEqual(self.c.balance, 150)

    @override_settings(MSG91_AUTH_KEY="a", MSG91_TEMPLATE_ID="t")
    def test_sms_hides_code(self):
        self.client.force_authenticate(None)
        with patch("core.sms.send_otp") as send:
            res = self.client.post("/api/otp/send", {"phone": "9876543210"})
        self.assertEqual(res.data, {"sent": True, "existing": False})
        body = {"phone": "9876543210", "code": send.call_args.args[1], "dob": "1990-01-01", "consent": True}
        self.assertIn("token", self.client.post("/api/otp/verify", body).data)

    @override_settings(FIREBASE_CREDENTIALS="x.json")
    def test_host_is_pushed_and_failure_is_harmless(self):
        self.client.force_authenticate(self.h)
        self.assertEqual(self.client.post("/api/me/push", {"token": "abc"}).status_code, 204)
        self.client.force_authenticate(self.c)
        with patch("core.push._send", side_effect=RuntimeError) as send, \
                self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.start().status_code, 201)
        self.assertEqual(send.call_args.args[0], "abc")

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_voice_upload_is_checked(self):
        User.objects.filter(pk=self.h.pk).update(verified=False)
        self.client.force_authenticate(User.objects.get(pk=self.h.pk))
        bad = SimpleUploadedFile("a.m4a", b"not audio at all")
        self.assertEqual(self.client.post("/api/me/voice", {"clip": bad}).status_code, 400)
        good = SimpleUploadedFile("a.m4a", b"\x00\x00\x00\x18ftypM4A " + b"0" * 100)
        self.assertEqual(self.client.post("/api/me/voice", {"clip": good}).status_code, 204)

    def test_delete_account(self):
        sid = self.start("chat").data["id"]
        self.accept(sid)
        self.assertEqual(self.client.post("/api/me/delete", {"confirm": "DELETE"}).status_code, 204)
        self.c.refresh_from_db(); self.h.refresh_from_db()
        self.assertEqual((self.c.is_active, self.c.phone, self.h.busy), (False, None, False))

    def test_public_pages(self):
        self.client.force_authenticate(None)
        for url in ("/privacy", "/terms", "/delete-account"):
            self.assertEqual(self.client.get(url).status_code, 200)

    @override_settings(BONUS_PERCENT=20)
    def test_profile_hosts_and_cashback(self):
        self.assertEqual(self.client.post("/api/me/profile", {"avatar": 9}).status_code, 400)
        self.assertEqual(self.client.post("/api/me/profile", {"city": "Surat"}).data["city"], "Surat")
        self.assertEqual(self.client.get("/api/hosts").data[0]["rating"], None)
        p = Payment.objects.create(user=self.c, order_id="o2", amount=50)
        credit(p, {"id": "p2", "order_id": "o2", "amount": 5000, "currency": "INR", "status": "captured"})
        self.c.refresh_from_db()
        self.assertEqual(self.c.balance, 160)

    def test_contact_details_blocked(self):
        sid = self.start("chat").data["id"]
        self.accept(sid)
        url = f"/api/sessions/{sid}/messages"
        for text in ("call 98765 43210", "pay me at asha@okaxis", "see www.example.com"):
            self.assertEqual(self.client.post(url, {"text": text}).status_code, 400, text)
        self.assertEqual(self.client.post(url, {"text": "I woke at 10.30 today"}).status_code, 200)

    def test_host_rules_upi_and_suspend(self):
        self.client.force_authenticate(self.h)
        self.assertEqual(self.client.post("/api/hosts/online", {"online": True}).status_code, 400)
        self.client.post("/api/me/rules")
        self.assertEqual(self.client.post("/api/hosts/online", {"online": True}).status_code, 200)
        User.objects.filter(pk=self.h.pk).update(balance=200)
        self.assertEqual(self.client.post("/api/wallet/withdraw", {"amount": 100}).status_code, 400)
        self.client.post("/api/me/profile", {"upi": "asha@okaxis"})
        self.assertEqual(self.client.post("/api/wallet/withdraw", {"amount": 100}).status_code, 201)
        suspend(self.h)
        self.h.refresh_from_db()
        self.assertFalse(self.h.is_active or self.h.online)

    def test_no_age_confirmation_no_hosting(self):
        User.objects.filter(pk=self.h.pk).update(age_confirmed=False, rules_accepted=timezone.now())
        self.assertEqual(self.client.get("/api/hosts").data, [])
        self.assertEqual(self.start().status_code, 400)
        self.client.force_authenticate(User.objects.get(pk=self.h.pk))
        self.assertEqual(self.client.post("/api/hosts/online", {"online": True}).status_code, 403)

    def test_abandoned_chat_stops_billing(self):
        sid = self.start("chat").data["id"]
        self.accept(sid)
        now = timezone.now()
        Session.objects.filter(pk=sid).update(connected=now - timedelta(minutes=5),
            caller_seen=now - timedelta(minutes=4), host_seen=now)
        self.assertEqual(expire(), 1)
        self.assertEqual(Session.objects.get(pk=sid).cost, 5)
