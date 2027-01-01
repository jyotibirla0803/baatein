"""Wallet top-up orders. Fixed packs, or the exact amount needed for a booking."""
from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from . import payments

MIN_TOPUP, MAX_TOPUP = 50, 15000

@api_view(["POST"])
def create_order(request):
    value = str(request.data.get("amount", ""))
    if request.user.role != "caller" or not value.isdigit() or not MIN_TOPUP <= int(value) <= MAX_TOPUP:
        raise ValidationError(f"Enter an amount from ₹{MIN_TOPUP} to ₹{MAX_TOPUP}.")
    if not (settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET):
        return Response({"detail": "Payments are not configured."}, status=503)
    try:
        order_id = payments.create_order(request.user, int(value))
    except OSError:
        return Response({"detail": "Could not reach Razorpay. Try again."}, status=502)
    return Response({"key": settings.RAZORPAY_KEY_ID, "order_id": order_id, "amount": int(value) * 100})
