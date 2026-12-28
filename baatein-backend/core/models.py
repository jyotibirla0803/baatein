import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models

def clip_path(user, filename):
    return f"voice/{uuid.uuid4().hex}.m4a"

class User(AbstractUser):
    ROLES = [("caller", "Caller"), ("host", "Host")]
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True)
    role = models.CharField(max_length=6, choices=ROLES, default="caller")
    name = models.CharField(max_length=40, blank=True)
    language = models.CharField(max_length=20, default="Hindi")
    dob = models.DateField(null=True)
    avatar = models.PositiveSmallIntegerField(default=0)
    gender = models.CharField(max_length=6, blank=True,
        choices=[("female", "Female"), ("male", "Male"), ("other", "Other")])
    favourites = models.ManyToManyField("self", symmetrical=False, blank=True, related_name="+")
    city = models.CharField(max_length=40, blank=True)
    bio = models.CharField(max_length=120, blank=True)
    category = models.CharField(max_length=20, blank=True)
    upi = models.CharField(max_length=60, blank=True)
    consented_at = models.DateTimeField(null=True, blank=True)
    rules_accepted = models.DateTimeField(null=True, blank=True)
    age_confirmed = models.BooleanField("18+ personally confirmed", default=False)
    age_confirmed_by = models.CharField(max_length=150, blank=True)
    age_confirmed_at = models.DateTimeField(null=True, blank=True)
    balance = models.PositiveIntegerField(default=0)
    verified = models.BooleanField(default=False, help_text="Host voice/KYC check passed")
    online = models.BooleanField(default=False)
    busy = models.BooleanField(default=False)
    push_token = models.CharField(max_length=512, blank=True)
    voice_clip = models.FileField(upload_to=clip_path, blank=True)
    blocked = models.ManyToManyField("self", symmetrical=False, blank=True)

    def save(self, *args, **kwargs):
        erased = self.username.startswith("deleted-")
        if erased:
            self.gender = ""
        super().save(*args, **kwargs)
        if erased:
            self.favourites.clear()

class Entry(models.Model):
    """Every change to a balance, for audit."""
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    amount = models.IntegerField()
    note = models.CharField(max_length=60)
    at = models.DateTimeField(auto_now_add=True)

class Session(models.Model):
    caller = models.ForeignKey(User, on_delete=models.PROTECT, related_name="made")
    host = models.ForeignKey(User, on_delete=models.PROTECT, related_name="received")
    kind = models.CharField(max_length=4)
    rate = models.PositiveIntegerField()
    max_minutes = models.PositiveIntegerField()
    started = models.DateTimeField(auto_now_add=True)
    accepted = models.DateTimeField(null=True)  # billing starts here
    ended = models.DateTimeField(null=True)
    connected = models.DateTimeField(null=True)  # both present: billing starts here
    last_seen_both = models.DateTimeField(null=True)  # calls
    caller_seen = models.DateTimeField(null=True)  # chats
    host_seen = models.DateTimeField(null=True)
    cost = models.PositiveIntegerField(default=0)
    rating = models.PositiveSmallIntegerField(null=True)

class Message(models.Model):
    session = models.ForeignKey(Session, on_delete=models.CASCADE)
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.CharField(max_length=500)
    at = models.DateTimeField(auto_now_add=True)

class Report(models.Model):
    by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    about = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    reason = models.CharField(max_length=300)
    resolved = models.BooleanField(default=False)
    at = models.DateTimeField(auto_now_add=True)

class Withdrawal(models.Model):
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    amount = models.PositiveIntegerField()
    upi = models.CharField(max_length=60, blank=True)
    paid = models.BooleanField(default=False)
    at = models.DateTimeField(auto_now_add=True)

class Payment(models.Model):
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    order_id = models.CharField(max_length=40, unique=True)
    payment_id = models.CharField(max_length=40, blank=True)  # set once credited
    amount = models.PositiveIntegerField()
    at = models.DateTimeField(auto_now_add=True)
