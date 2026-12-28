"""Gender and favourite hosts."""
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from .models import User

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
