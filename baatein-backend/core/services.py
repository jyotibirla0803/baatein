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
    ok = Session.objects.filter(pk=session.pk, host=host, accepted=None, ended=None,
        started__gt=ring_cutoff()).update(accepted=timezone.now())
    if not ok:
        raise ValidationError("This request is no longer open.")
    session.refresh_from_db()
    return session

@transaction.atomic
def end(session):
    """Bill from acceptance, on server time. Safe to call twice."""
    now = timezone.now()
    if not Session.objects.filter(pk=session.pk, ended=None).update(ended=now):
        session.refresh_from_db()
        return session
    session.refresh_from_db()
    if session.accepted:
        minutes = max(1, math.ceil((now - session.accepted).total_seconds() / 60))
        cost = min(minutes, session.max_minutes) * session.rate
        move(session.caller, -cost, f"{session.kind} #{session.pk}")
        move(session.host, cost * settings.HOST_SHARE_PERCENT // 100, f"earning #{session.pk}")
        Session.objects.filter(pk=session.pk).update(cost=cost)
        session.cost = cost
    User.objects.filter(pk=session.host_id).update(busy=False)
    transaction.on_commit(lambda: audio.close(session))
    return session

def expire():
    """End unanswered requests and sessions past their paid time."""
    count = 0
    for s in Session.objects.filter(ended=None):
        if s.accepted:
            stale = timezone.now() >= s.accepted + timedelta(minutes=s.max_minutes)
        else:
            stale = s.started <= ring_cutoff()
        if stale:
            s = end(s)
            if not s.accepted:  # host never answered
                User.objects.filter(pk=s.host_id).update(online=False)
            count += 1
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
