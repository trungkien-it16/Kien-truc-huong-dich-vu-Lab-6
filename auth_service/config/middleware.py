import jwt
from django.conf import settings
from django.http import JsonResponse

from api.models import User

PROTECTED = ("/auth", "/hello")


class JWTMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path not in PROTECTED:
            return self.get_response(request)
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return JsonResponse({"detail": "Thieu token"}, status=401)
        token = header[7:]
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
        except jwt.InvalidTokenError:
            return JsonResponse({"detail": "Token khong hop le hoac da het han"}, status=401)
        user = User.objects.filter(id_user=payload.get("id"), token=token).first()
        if not user:
            return JsonResponse({"detail": "Token da bi thu hoi"}, status=401)
        request.auth_user = {"idUser": user.id_user, "userName": user.user_name}
        return self.get_response(request)
