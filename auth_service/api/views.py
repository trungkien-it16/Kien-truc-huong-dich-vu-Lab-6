import base64
import binascii
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from django.conf import settings
from django.contrib.auth.hashers import check_password
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User


class LoginSerializer(serializers.Serializer):
    userName = serializers.CharField(max_length=255)
    password = serializers.CharField(help_text="Mat khau da ma hoa base64")


class Login(APIView):
    @extend_schema(request=LoginSerializer, responses=dict, auth=[])
    def post(self, request):
        data = LoginSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            password = base64.b64decode(data.validated_data["password"], validate=True).decode()
        except (binascii.Error, UnicodeDecodeError):
            return Response({"detail": "password phai duoc ma hoa base64"}, status=400)
        user = User.objects.filter(user_name=data.validated_data["userName"]).first()
        if not user or not check_password(password, user.password):
            return Response({"detail": "Sai tai khoan hoac mat khau"}, status=401)
        payload = {"id": user.id_user, "jti": uuid4().hex[:8],
                   "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_MINUTES)}
        user.token = jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
        user.save(update_fields=["token"])
        return Response({"token": user.token})


class Auth(APIView):
    @extend_schema(responses=dict)
    def get(self, request):
        return Response(request._request.auth_user)


class Hello(APIView):
    @extend_schema(responses=str)
    def get(self, request):
        return Response({"message": "Hello World"})


class PublicHello(APIView):
    @extend_schema(responses=str, auth=[])
    def get(self, request):
        return Response({"message": "Hello World"})
