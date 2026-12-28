import json, urllib.parse, urllib.request
from django.conf import settings

def configured():
    return bool(settings.MSG91_AUTH_KEY and settings.MSG91_TEMPLATE_ID)

def send_otp(phone, code):
    """Send our own code through MSG91. Raises OSError or ValueError on failure."""
    query = urllib.parse.urlencode({"template_id": settings.MSG91_TEMPLATE_ID,
        "mobile": f"91{phone}", "otp": code, "otp_expiry": 5})
    req = urllib.request.Request(f"https://control.msg91.com/api/v5/otp?{query}", method="POST",
        headers={"authkey": settings.MSG91_AUTH_KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as res:
        if json.load(res).get("type") != "success":
            raise ValueError("MSG91 rejected the request")
