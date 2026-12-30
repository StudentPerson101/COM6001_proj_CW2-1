import secrets
from threading import Event, Lock

from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

closing = Event()
delivered = Event()
writes = Lock()


@require_POST
def close(request):
    nonce = secrets.token_hex(24)
    page = render(request, "closing.html", dict(nonce=nonce))
    page["Content-Security-Policy"] = (
        f"default-src 'self'; script-src 'nonce-{nonce}'; frame-ancestors 'none'"
    )
    closing.set()
    return page


@require_POST
def acknowledge(request):
    if not closing.is_set():
        return HttpResponse(status=409)
    delivered.set()
    return HttpResponse(status=204)
