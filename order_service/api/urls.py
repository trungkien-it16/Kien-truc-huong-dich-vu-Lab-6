from django.urls import path

from . import views

urlpatterns = [
    path("orders", views.OrderList.as_view()),
    path("orders/<int:pk>", views.OrderDetail.as_view()),
    path("order_items", views.ItemList.as_view()),
    path("order_items/<int:pk>", views.ItemDetail.as_view()),
]
