from django.urls import path

from . import views

urlpatterns = [
    path("reports/orders", views.OrderReports.as_view()),
    path("reports/orders/<int:order_id>", views.OrderReportDetail.as_view()),
    path("reports/products", views.ProductReports.as_view()),
    path("reports/products/<int:product_id>", views.ProductReportDetail.as_view()),
]
