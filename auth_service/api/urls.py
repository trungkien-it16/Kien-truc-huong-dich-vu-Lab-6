from django.urls import path

from . import views

urlpatterns = [
    path("", views.Login.as_view()),
    path("auth", views.Auth.as_view()),
    path("hello", views.Hello.as_view()),
    path("hello-public", views.PublicHello.as_view()),
]
