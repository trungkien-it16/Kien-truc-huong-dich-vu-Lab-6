import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.http import JsonResponse

PUBLIC = ("/docs", "/schema")


class JWTMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path in PUBLIC:
            return self.get_response(request)
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return JsonResponse({"detail": "Thieu token"}, status=401)
        try:
            with urlopen(Request(settings.AUTH_URL, headers={"Authorization": header}), timeout=5) as res:
                request.auth_user = json.load(res)
        except HTTPError:
            return JsonResponse({"detail": "Token khong hop le hoac da het han"}, status=401)
        except URLError:
            return JsonResponse({"detail": "Khong ket noi duoc Auth Service"}, status=503)
        return self.get_response(request)
