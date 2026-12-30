import json, re, secrets
from datetime import date
from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.core.cache import cache
from django.db import transaction
from django.db.models import Avg, F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from .models import User, Session, Message, Report, Withdrawal, Payment
from . import services, audio, payments, sms, safety

class OtpThrottle(AnonRateThrottle):
    scope = "otp"

@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def app_config(request):
    return Response({
        "latest_version": settings.APP_LATEST_VERSION,
        "store_url": settings.APP_STORE_URL,
        "force_update": settings.APP_FORCE_UPDATE,
    })

def need(request, key):
    value = request.data.get(key)
    if value in (None, ""):
        raise ValidationError({key: "Required."})
    return str(value)

def as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError("Expected a number.")

@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([OtpThrottle])
def send_otp(request):
    phone = need(request, "phone")
    if not re.fullmatch(r"[6-9]\d{9}", phone):
        raise ValidationError("Enter a 10 digit mobile number.")
    if not (sms.configured() or settings.DEBUG):
        return Response({"detail": "SMS is not configured."}, status=503)
    if not cache.add(f"cool:{phone}", 1, 60):
        raise ValidationError("Wait a minute before asking again.")
    # Caps SMS spend and stops someone flooding a number.
    cache.add(f"day:{phone}", 0, 86400)
    if cache.incr(f"day:{phone}") > settings.OTP_PER_NUMBER_PER_DAY:
        raise ValidationError("Too many codes today. Try again tomorrow.")
    code = f"{secrets.randbelow(10**6):06}"
    cache.set(f"otp:{phone}", [make_password(code), 0], 300)
    if not sms.configured():
        return Response({
            "dev_code": code,
            "existing": User.objects.filter(phone=phone).exists(),
        })
    try:
        sms.send_otp(phone, code)
    except (OSError, ValueError):
        cache.delete(f"cool:{phone}")
        return Response({"detail": "Could not send the SMS. Try again."}, status=502)
    return Response({"sent": True, "existing": User.objects.filter(phone=phone).exists()})

@api_view(["POST"])
@permission_classes([AllowAny])
def verify_otp(request):
    phone, code = need(request, "phone"), need(request, "code")
    saved = cache.get(f"otp:{phone}")
    if not saved or saved[1] >= 5:
        raise ValidationError("Ask for a new code.")
    if not check_password(code, saved[0]):
        cache.set(f"otp:{phone}", [saved[0], saved[1] + 1], 300)
        raise ValidationError("Wrong code.")
    user = User.objects.filter(phone=phone).first()
    if not user:
        try:
            dob = date.fromisoformat(need(request, "dob"))
        except ValueError:
            raise ValidationError("Use YYYY-MM-DD for dob.")
        t = date.today()
        if t.year - dob.year - ((t.month, t.day) < (dob.month, dob.day)) < 18:
            raise ValidationError("You must be 18 or older.")
        if request.data.get("consent") not in (True, "true", "True"):
            raise ValidationError("Accept the terms and privacy notice to continue.")
        role = request.data.get("role", "caller")
        if role not in ("caller", "host"):
            raise ValidationError("Bad role.")
        user = User.objects.create_user(username=phone, phone=phone, dob=dob, role=role,
            name=safety.check(str(request.data.get("name", ""))[:40]), consented_at=timezone.now(),
            language=str(request.data.get("language", "Hindi"))[:20], avatar=secrets.randbelow(8))
    if not user.is_active:
        raise PermissionDenied("Account disabled.")
    cache.delete(f"otp:{phone}")
    return Response({"token": Token.objects.get_or_create(user=user)[0].key})

def me_data(u):
    return {"id": u.pk, "name": u.name, "role": u.role, "balance": u.balance,
        "verified": u.verified and (u.role != "host" or u.age_confirmed), "online": u.online, "voice_sent": bool(u.voice_clip),
        "avatar": u.avatar, "language": u.language, "city": u.city, "bio": u.bio, "category": u.category, "upi": u.upi, "rules_accepted": bool(u.rules_accepted),
        "member_since": u.date_joined, "rates": settings.RATES, "bonus_percent": settings.BONUS_PERCENT,
        "history": list(u.entry_set.order_by("-pk").values("amount", "note", "at")[:50])}

@api_view(["GET"])
def me(request):
    return Response(me_data(request.user))


@api_view(["POST"])
def create_order(request):
    amount = as_int(need(request, "amount"))
    if request.user.role != "caller" or amount not in (50, 100, 500):
        raise ValidationError("Pick 50, 100 or 500.")
    if not (settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET):
        return Response({"detail": "Payments are not configured."}, status=503)
    try:
        order_id = payments.create_order(request.user, amount)
    except OSError:
        return Response({"detail": "Could not reach Razorpay. Try again."}, status=502)
    return Response({"key": settings.RAZORPAY_KEY_ID, "order_id": order_id, "amount": amount * 100})

@api_view(["POST"])
def verify_payment(request):
    order_id, payment_id = need(request, "razorpay_order_id"), need(request, "razorpay_payment_id")
    payment = get_object_or_404(Payment, order_id=order_id, user=request.user)
    if not payments.signed(f"{order_id}|{payment_id}".encode(),
            need(request, "razorpay_signature"), settings.RAZORPAY_KEY_SECRET):
        raise ValidationError("Payment could not be verified.")
    try:
        done = payments.credit(payment, payments.fetch_payment(payment_id))
    except OSError:
        done = False  # the webhook will credit it
    return Response({"credited": done})

@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def razorpay_webhook(request):
    raw = request.body
    if not payments.signed(raw, request.headers.get("X-Razorpay-Signature", ""),
            settings.RAZORPAY_WEBHOOK_SECRET):
        return Response(status=400)
    event = json.loads(raw)
    if event.get("event") in ("payment.captured", "order.paid"):
        info = event["payload"]["payment"]["entity"]
        payment = Payment.objects.filter(order_id=info.get("order_id")).first()
        if payment:
            payments.credit(payment, info)
    return Response(status=200)

@api_view(["GET"])
def hosts(request):
    q = User.objects.filter(role="host", verified=True, age_confirmed=True, online=True, busy=False, is_active=True)
    q = q.exclude(blocked=request.user).exclude(pk__in=request.user.blocked.values("pk"))
    if lang := request.query_params.get("language"):
        q = q.filter(language=lang)
    q = q.annotate(stars=Avg("received__rating")).order_by(F("stars").desc(nulls_last=True), "pk")
    return Response([{"id": h.pk, "name": h.name, "language": h.language, "avatar": h.avatar,
        "age": age(h.dob), "city": h.city, "bio": h.bio, "category": h.category,
        "rating": round(h.stars, 1) if h.stars else None} for h in q[:100]])

@api_view(["POST"])
def set_online(request):
    u = request.user
    if u.role != "host" or not (u.verified and u.age_confirmed):
        raise PermissionDenied("Waiting for approval.")
    u.online = request.data.get("online") in (True, "true", "True", "1", 1)
    if u.online and not u.rules_accepted:
        raise ValidationError("Accept the host rules first.")
    u.save(update_fields=["online"])
    return Response({"online": u.online})

def age(dob):
    t = date.today()
    return t.year - dob.year - ((t.month, t.day) < (dob.month, dob.day)) if dob else None

def card(u):
    return {"id": u.pk, "name": u.name, "avatar": u.avatar}

def data(s):
    return {"host": card(s.host), "caller": card(s.caller),"id": s.pk, "kind": s.kind, "rate": s.rate, "max_minutes": s.max_minutes,
        "started": s.started, "accepted": s.accepted, "connected": s.connected,
        "elapsed": int((timezone.now() - s.connected).total_seconds()) if s.connected else 0,
        "ended": s.ended, "cost": s.cost}

def mine(request, pk):
    return get_object_or_404(Session, Q(caller=request.user) | Q(host=request.user), pk=pk)

@api_view(["GET", "POST"])
def sessions(request):
    if request.method == "POST":
        s = services.start(request.user, as_int(need(request, "host")), need(request, "kind"))
        return Response(data(s), status=201)
    q = Session.objects.filter(Q(caller=request.user) | Q(host=request.user)).select_related("host", "caller").order_by("-pk")
    return Response([data(s) for s in q[:50]])

@api_view(["POST"])
def end_session(request, pk):
    return Response(data(services.end(mine(request, pk))))

@api_view(["GET", "POST"])
def messages(request, pk):
    s = mine(request, pk)
    if s.ended:
        raise ValidationError("Chat is closed.")
    services.seen(s, request.user)
    if request.method == "POST":
        expired = (not s.accepted or
            (timezone.now() - s.connected).total_seconds() >= s.max_minutes * 60)
        if s.kind != "chat" or expired:
            raise ValidationError("Chat is closed.")
        Message.objects.create(session=s, sender=request.user, text=safety.check(need(request, "text")[:500]))
    return Response(list(s.message_set.order_by("pk").values("sender_id", "text", "at")))

@api_view(["POST"])
@transaction.atomic
def rate(request, pk):
    stars = as_int(need(request, "stars"))
    q = Session.objects.filter(pk=pk, caller=request.user, ended__isnull=False, cost__gt=0, rating=None)
    if not 1 <= stars <= 5 or not q.update(rating=stars):
        raise ValidationError("Cannot rate this session.")
    return Response(status=204)

@api_view(["POST"])
def report(request, pk):
    s = mine(request, pk)
    other = s.host if s.caller_id == request.user.pk else s.caller
    Report.objects.create(by=request.user, about=other, reason=need(request, "reason")[:300])
    request.user.blocked.add(other)
    services.end(s)
    return Response(status=204)

@api_view(["POST"])
@transaction.atomic
def withdraw(request):
    u = request.user
    amount = as_int(need(request, "amount"))
    if u.role != "host" or not u.verified or amount < settings.MIN_WITHDRAWAL:
        raise ValidationError(f"Verified hosts can withdraw ₹{settings.MIN_WITHDRAWAL} or more.")
    if not u.upi:
        raise ValidationError("Add your UPI ID first.")
    services.move(u, -amount, "withdrawal")
    Withdrawal.objects.create(user=u, amount=amount, upi=u.upi)
    return Response(status=201)

@api_view(["POST"])
def audio_token(request, pk):
    s = mine(request, pk)
    if not s.accepted:
        raise ValidationError("Waiting for the host to accept.")
    since = s.connected or timezone.now()
    left = int(s.max_minutes * 60 - (timezone.now() - since).total_seconds())
    if s.kind != "call" or s.ended or left <= 0:
        raise ValidationError("Call is closed.")
    if not (settings.LIVEKIT_URL and settings.LIVEKIT_API_KEY and settings.LIVEKIT_API_SECRET):
        return Response({"detail": "Audio server not configured."}, status=503)
    # Short life: it is only needed to join, and stops late re-entry.
    return Response({"url": settings.LIVEKIT_URL, "token": audio.token(s, request.user, min(left, 60))})

@api_view(["POST"])
def accept_session(request, pk):
    return Response(data(services.accept(mine(request, pk), request.user)))

@api_view(["POST"])
@transaction.atomic
def push_token(request):
    token = str(request.data.get("token", ""))[:512]
    if token:  # one phone rings for one account only
        User.objects.filter(push_token=token).exclude(pk=request.user.pk).update(push_token="")
    User.objects.filter(pk=request.user.pk).update(push_token=token)
    return Response(status=204)

@api_view(["POST"])
def voice(request):
    u = request.user
    if u.role != "host" or (u.verified and u.age_confirmed):
        raise ValidationError("Not needed for this account.")
    clip = request.FILES.get("clip")
    if not clip or clip.size > 2 * 1024 * 1024 or clip.read(12)[4:8] != b"ftyp":
        raise ValidationError("Record a short clip (under 2 MB) and try again.")
    clip.seek(0)
    if u.voice_clip:
        u.voice_clip.delete(save=False)
    u.voice_clip = clip
    u.save(update_fields=["voice_clip"])
    return Response(status=204)

@api_view(["POST"])
def delete_account(request):
    if request.data.get("confirm") != "DELETE":
        raise ValidationError("Confirmation required.")
    services.delete_account(request.user)
    return Response(status=204)

@api_view(["POST"])
def profile(request):
    u, changed = request.user, []
    for key, size in (("name", 40), ("city", 40), ("bio", 120), ("language", 20), ("category", 20)):
        if key in request.data:
            value = str(request.data[key]).strip()[:size]
            if (key in ("name", "language") and not value) or (
                    key == "category" and value and value not in settings.CATEGORIES):
                raise ValidationError(f"Check your {key}.")
            setattr(u, key, safety.check(value))
            changed.append(key)
    if "upi" in request.data:
        u.upi = str(request.data["upi"]).strip()
        if u.role != "host" or not re.fullmatch(r"[\w.\-]{2,40}@[A-Za-z]{2,18}", u.upi):
            raise ValidationError("Enter a valid UPI ID, like name@bank.")
        changed.append("upi")
    if "avatar" in request.data:
        u.avatar = as_int(request.data["avatar"])
        if not 0 <= u.avatar < 8:
            raise ValidationError("Pick an avatar.")
        changed.append("avatar")
    u.save(update_fields=changed)
    return Response(me_data(u))

@api_view(["POST"])
def accept_rules(request):
    u = request.user
    if u.role != "host":
        raise ValidationError("Hosts only.")
    u.rules_accepted = timezone.now()
    u.save(update_fields=["rules_accepted"])
    return Response(me_data(u))

@api_view(["POST"])
def connected(request, pk):
    s = mine(request, pk)
    if s.kind == "call" and s.accepted and not s.ended and audio.configured():
        services.check_call(s)
        s.refresh_from_db()
    return Response(data(s))
