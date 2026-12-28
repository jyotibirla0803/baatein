import logging
import math
from datetime import timedelta
from django.conf import settings
from django.db import transaction
from django.db.models import F, Q
from rest_framework.authtoken.models import Token
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from .models import User, Entry, Session, Message, Withdrawal
from . import audio, push

def move(user, amount, note):
    """Change a balance atomically; never below zero."""
    with transaction.atomic():
        q = User.objects.filter(pk=user.pk)
        if amount < 0:
            q = q.filter(balance__gte=-amount)
        if not q.update(balance=F("balance") + amount):
            raise ValidationError("Not enough balance.")
        Entry.objects.create(user=user, amount=amount, note=note)

@transaction.atomic
def start(caller, host_id, kind):
    if caller.role != "caller" or kind not in settings.RATES:
        raise ValidationError("Not allowed.")
    caller = User.objects.select_for_update().get(pk=caller.pk)
    if Session.objects.filter(caller=caller, ended=None).exists():
        raise ValidationError("End your current session first.")
    rate = settings.RATES[kind]
    if caller.balance < rate:
        raise ValidationError("Not enough balance.")
    free = User.objects.filter(pk=host_id, role="host", verified=True, age_confirmed=True, online=True, busy=False,
        is_active=True).exclude(blocked=caller).exclude(pk__in=caller.blocked.values("pk"))
    if not free.update(busy=True):
        raise ValidationError("Host is not available.")
    session = Session.objects.create(caller=caller, host_id=host_id, kind=kind, rate=rate,
        max_minutes=caller.balance // rate)
    transaction.on_commit(lambda: push.ring(session))
    return session

def ring_cutoff():
    return timezone.now() - timedelta(seconds=settings.RING_SECONDS)

def accept(session, host):
    now = timezone.now()
    live = session.kind == "call" and audio.configured()
    ok = Session.objects.filter(pk=session.pk, host=host, accepted=None, ended=None,
        started__gt=ring_cutoff()).update(accepted=now, connected=None if live else now,
        caller_seen=now, host_seen=now)
    if not ok:
        raise ValidationError("This request is no longer open.")
    session.refresh_from_db()
    if live:
        try:
            audio.create(session)
        except Exception:
            end(session)
            raise ValidationError("Calling is unavailable. You were not charged.")
    return session

@transaction.atomic
def end(session, at=None):
    """Bill only time both sides were connected, on server time. Safe to call twice."""
    now = timezone.now()
    if not Session.objects.filter(pk=session.pk, ended=None).update(ended=now):
        session.refresh_from_db()
        return session
    session.refresh_from_db()
    if session.connected:
        seconds = (min(at or now, now) - session.connected).total_seconds()
        minutes = max(1, math.ceil(seconds / 60))
        cost = min(minutes, session.max_minutes) * session.rate
        move(session.caller, -cost, f"{session.kind} #{session.pk}")
        move(session.host, cost * settings.HOST_SHARE_PERCENT // 100, f"earning #{session.pk}")
        Session.objects.filter(pk=session.pk).update(cost=cost)
        session.cost = cost
    User.objects.filter(pk=session.host_id).update(busy=False)
    transaction.on_commit(lambda: audio.close(session))
    return session

def check_call(session):
    """Ask LiveKit who is really in the room; never trust the phones for billing."""
    people = audio.count(session)
    now = timezone.now()
    live = Session.objects.filter(pk=session.pk, ended=None)
    if people is None:
        return
    if people >= 2:
        live.filter(connected=None).update(connected=now)
        live.update(last_seen_both=now)
    elif session.connected:
        last = session.last_seen_both or session.connected
        if (now - last).total_seconds() > settings.DROP_SECONDS:
            end(session, at=last)
    elif (now - session.accepted).total_seconds() > settings.CONNECT_SECONDS:
        end(session)

def seen(session, user):
    field = "caller_seen" if user.pk == session.caller_id else "host_seen"
    Session.objects.filter(pk=session.pk).update(**{field: timezone.now()})

def _tick(s):
    now = timezone.now()
    if not s.accepted:
        if s.started <= ring_cutoff():
            end(s)
            User.objects.filter(pk=s.host_id).update(online=False)  # never answered
    elif s.connected and now >= s.connected + timedelta(minutes=s.max_minutes):
        end(s)
    elif s.kind == "call" and audio.configured():
        check_call(s)
    elif s.kind == "chat":
        oldest = min(s.caller_seen or s.accepted, s.host_seen or s.accepted)
        if (now - oldest).total_seconds() > settings.CHAT_IDLE_SECONDS:
            end(s, at=oldest)

def expire():
    """Run often: ends unanswered, dropped and used-up sessions."""
    count = 0
    for s in Session.objects.filter(ended=None):
        try:
            _tick(s)
            count += Session.objects.filter(pk=s.pk, ended__isnull=False).exists()
        except Exception:  # one bad session must not stop the rest
            logging.getLogger(__name__).exception("expire failed for session %s", s.pk)
    return count

def delete_account(user):
    """Erase personal data. Money records stay, linked to an empty account."""
    for s in Session.objects.filter(Q(caller=user) | Q(host=user), ended=None):
        end(s)
    with transaction.atomic():
        u = User.objects.select_for_update().get(pk=user.pk)
        if u.role == "host" and (u.balance >= settings.MIN_WITHDRAWAL
                or Withdrawal.objects.filter(user=u, paid=False).exists()):
            raise ValidationError("Withdraw your earnings and wait for payment first.")
        if u.voice_clip:
            name, storage = u.voice_clip.name, u.voice_clip.storage
            transaction.on_commit(lambda: storage.delete(name))
        Message.objects.filter(sender=u).delete()
        Token.objects.filter(user=u).delete()
        u.blocked.clear()
        u.username, u.phone, u.dob = f"deleted-{u.pk}", None, None
        u.city = u.bio = u.category = u.upi = ""
        u.name = u.first_name = u.last_name = u.email = u.push_token = u.voice_clip = ""
        u.is_active = u.online = u.busy = u.verified = False
        u.set_unusable_password()
        u.save()

def suspend(user):
    """Block sign-in and end anything in progress."""
    for s in Session.objects.filter(Q(caller=user) | Q(host=user), ended=None):
        end(s)
    Token.objects.filter(user=user).delete()
    User.objects.filter(pk=user.pk).update(is_active=False, online=False, push_token="")
