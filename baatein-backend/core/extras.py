"""Gender, favourite hosts and the public host list."""
from django.conf import settings
from django.db.models import Avg, F, Q
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, authentication_classes, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.throttling import AnonRateThrottle
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from .models import Message, Session, User
from . import safety, services

AVATARS = {"female": [0, 2, 4, 6], "male": [1, 3, 5, 7], "other": list(range(8))}

@api_view(["GET"])
def extra(request):
    u = request.user
    hosts = User.objects.filter(role="host", online=True).exclude(gender="")
    return Response({"gender": u.gender, "favourites": list(u.favourites.values_list("pk", flat=True)),
        "genders": dict(hosts.values_list("pk", "gender"))})

@api_view(["POST"])
def gender(request):
    u, value = request.user, str(request.data.get("gender", ""))
    if value not in AVATARS:
        raise ValidationError("Pick a gender.")
    u.gender = value
    if u.avatar not in AVATARS[value]:
        u.avatar = AVATARS[value][0]
    u.save(update_fields=["gender", "avatar"])
    return Response({"gender": u.gender, "avatar": u.avatar})

@api_view(["POST"])
def favourite(request):
    pk = str(request.data.get("host", ""))
    host = User.objects.filter(pk=int(pk), role="host", is_active=True).first() if pk.isdigit() else None
    if not host:
        raise ValidationError("Host not found.")
    if request.data.get("on") in (True, "true", "True"):
        request.user.favourites.add(host)
    else:
        request.user.favourites.remove(host)
    return Response(status=204)

class BrowseThrottle(AnonRateThrottle):
    scope = "browse"
    rate = "60/min"

@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([BrowseThrottle])
def public_hosts(request):
    """For visitors who are not signed in. No age, city or other personal detail."""
    q = User.objects.filter(role="host", verified=True, age_confirmed=True, online=True, busy=False,
        is_active=True).annotate(stars=Avg("received__rating")).order_by(F("stars").desc(nulls_last=True), "pk")
    return Response({"rates": settings.RATES, "hosts": [{"id": h.pk, "name": h.name, "avatar": h.avatar,
        "language": h.language, "category": h.category,
        "rating": round(h.stars, 1) if h.stars else None} for h in q[:30]]})

@api_view(["GET"])
def recents(request):
    me = request.user
    as_host = me.role == "host"
    mine = Session.objects.filter(host=me) if as_host else Session.objects.filter(caller=me)
    blocked = set(me.blocked.values_list("pk", flat=True))
    rows = []
    for s in mine.filter(ended__isnull=False).select_related("host", "caller").order_by("-pk")[:50]:
        other = s.caller if as_host else s.host
        row = {"id": s.pk, "kind": s.kind, "started": s.started, "cost": s.cost, "rating": s.rating,
            "seconds": int((s.ended - s.connected).total_seconds()) if s.connected and (s.cost or not s.rate) else 0,
            "name": other.name, "avatar": other.avatar}
        if not as_host:  # callers see host availability; hosts never see a caller’s presence
            free = other.is_active and other.online and other.pk not in blocked
            row.update(host=other.pk, status="busy" if free and other.busy else "online" if free else "offline",
                last_active=other.last_login if other.is_active else None)
        rows.append(row)
    return Response(rows)

@api_view(["POST"])
def first_message(request, pk):
    """Messages before the chat starts. The caller pays nothing until the host replies."""
    me = request.user
    s = get_object_or_404(Session, Q(caller=me) | Q(host=me), pk=pk, kind="chat", ended=None)
    text = safety.check(str(request.data.get("text", "")).strip()[:500])
    if not text:
        raise ValidationError("Type a message.")
    if s.accepted is None:
        if me.pk == s.host_id:
            services.accept(s, me)  # replying starts the chat
        elif s.message_set.count() >= 3:
            raise ValidationError("Wait for the host to reply.")
    Message.objects.create(session=s, sender=me, text=text)
    return Response(list(s.message_set.order_by("pk").values("sender_id", "text", "at")))
