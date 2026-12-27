import re
from rest_framework.exceptions import ValidationError

# Phone numbers, links, emails and UPI IDs. It will not catch numbers spelled out in words.
CONTACT = re.compile(r"(\d[\s\-.()]*){8,}|https?://|www\.|[\w.\-]+@\w+|\w\.(com|in|me|co)\b", re.I)

def check(text):
    if CONTACT.search(text):
        raise ValidationError("Sharing numbers, links or payment IDs is not allowed.")
    return text
