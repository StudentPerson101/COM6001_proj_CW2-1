from django.http import HttpResponseForbidden


def loopback(next_view):
    def handle(request):
        request.get_host()
        if request.META.get("REMOTE_ADDR") != "127.0.0.1":
            return HttpResponseForbidden()
        from .lifecycle import closing, writes

        if request.method == "POST":
            with writes:
                if closing.is_set() and request.path != "/closed/":
                    return HttpResponseForbidden("MDI is closing.")
                response = next_view(request)
        else:
            response = next_view(request)
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        )
        response["Cache-Control"] = "no-store"
        return response

    return handle
