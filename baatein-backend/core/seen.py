from datetime import timedelta
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from .models import User

class SeenTokenAuthentication(TokenAuthentication):
    """Token sign-in that also notes when the person last used the app (at most once a minute)."""
    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        now = timezone.now()
        if not user.last_login or now - user.last_login > timedelta(minutes=1):
            User.objects.filter(pk=user.pk).update(last_login=now)
            user.last_login = now
        return user, token
