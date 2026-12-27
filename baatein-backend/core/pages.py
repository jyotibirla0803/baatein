from django.conf import settings
from django.shortcuts import render

def page(request, template):
    return render(request, template, {**settings.LEGAL, "rates": settings.RATES,
        "share": settings.HOST_SHARE_PERCENT, "minimum": settings.MIN_WITHDRAWAL})
