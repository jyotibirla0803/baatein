import base64, hashlib, hmac, json, urllib.request
from django.conf import settings
from django.db import transaction
from .models import Payment
from .services import move

def _call(path, body=None):
    auth = base64.b64encode(f"{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}".encode()).decode()
    req = urllib.request.Request("https://api.razorpay.com/v1/" + path,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.load(res)

def create_order(user, rupees):
    order = _call("orders", {"amount": rupees * 100, "currency": "INR"})
    Payment.objects.create(user=user, order_id=order["id"], amount=rupees)
    return order["id"]

def signed(message: bytes, signature, secret):
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return bool(secret) and hmac.compare_digest(expected.encode(), str(signature).encode())

def fetch_payment(payment_id):
    return _call(f"payments/{payment_id}")

@transaction.atomic
def credit(payment, info):
    """Add money once, and only for a captured payment of the exact amount."""
    if (info.get("status") != "captured" or info.get("order_id") != payment.order_id
            or info.get("amount") != payment.amount * 100 or info.get("currency") != "INR"):
        return False
    if Payment.objects.filter(pk=payment.pk, payment_id="").update(payment_id=info["id"]):
        move(payment.user, payment.amount, "top-up")
        if bonus := payment.amount * settings.BONUS_PERCENT // 100:
            move(payment.user, bonus, "cashback")
    return True
