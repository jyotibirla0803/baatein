import logging
from datetime import timedelta
from django.conf import settings

def _send(token, title, body, seconds=None):
    import firebase_admin
    from firebase_admin import credentials, messaging
    if not firebase_admin._apps:
        firebase_admin.initialize_app(credentials.Certificate(settings.FIREBASE_CREDENTIALS),
            {"httpTimeout": 5})
    messaging.send(messaging.Message(token=token,
        notification=messaging.Notification(title=title, body=body),
        android=messaging.AndroidConfig(priority="high",
            ttl=timedelta(seconds=seconds or settings.RING_SECONDS),
            notification=messaging.AndroidNotification(channel_id="calls", sound="default"))))

def ring(session):
    """Tell the host about a new request. A push failure never blocks the session."""
    host = session.host
    if not (settings.FIREBASE_CREDENTIALS and host.push_token):
        return
    try:
        _send(host.push_token, f"Incoming {session.kind}",
              f"Open Baatein within {settings.RING_SECONDS} seconds to accept.")
    except Exception as e:
        if type(e).__name__ == "UnregisteredError":  # app was removed
            type(host).objects.filter(pk=host.pk).update(push_token="")
        logging.getLogger(__name__).warning("Push failed", exc_info=True)

def notify(user, title, body, seconds):
    """A reminder or notice. A push failure never stops the caller’s work."""
    if not (settings.FIREBASE_CREDENTIALS and user.push_token):
        return
    try:
        _send(user.push_token, title, body, seconds)
    except Exception:
        logging.getLogger(__name__).warning("Push failed", exc_info=True)
