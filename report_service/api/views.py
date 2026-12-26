from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import OrderReport, ProductReport
from .remote import fetch


class ReportLine(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    total_sold = serializers.IntegerField(min_value=1)
    revenue = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)
    cost = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)


class ReportInput(serializers.Serializer):
    order_id = serializers.IntegerField(min_value=1)
    items = ReportLine(many=True, allow_empty=False)


class OrderReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderReport
        fields = "__all__"


@transaction.atomic
def build_report(request):
    data = ReportInput(data=request.data)
    data.is_valid(raise_exception=True)
    order_id = data.validated_data["order_id"]
    order = fetch(request, f"{settings.ORDER_URL}/orders/{order_id}")
    if order["status"] != "completed":
        raise serializers.ValidationError({"detail": "Chi lap bao cao cho don completed"})
    lines = []
    for item in order["items"]:
        revenue = round(item["total_price"], 2)
        cost = round(item["cost_price"] * item["quantity"], 2)
        lines.append({"product_id": item["product_id"], "total_sold": item["quantity"],
                      "revenue": revenue, "cost": cost, "profit": round(revenue - cost, 2)})
    sent = sorted((i["product_id"], i["total_sold"], float(i["revenue"]), float(i["cost"]))
                  for i in data.validated_data["items"])
    real = sorted((i["product_id"], i["total_sold"], i["revenue"], i["cost"]) for i in lines)
    if sent != real:
        raise serializers.ValidationError({"detail": "Danh sach san pham khong khop voi don hang"})
    totals = {f"total_{key}": round(sum(line[key] for line in lines), 2)
              for key in ("revenue", "cost", "profit")}
    report, created = OrderReport.objects.update_or_create(order_id=order_id, defaults=totals)
    for line in lines:
        ProductReport.objects.update_or_create(
            order_report=report, product_id=line["product_id"],
            defaults=line)
    return report, created


def product_totals(request, **filters):
    rows = (ProductReport.objects.filter(**filters).values("product_id")
            .annotate(sold=Sum("total_sold"), rev=Sum("revenue"), cst=Sum("cost"), pft=Sum("profit"))
            .order_by("product_id"))
    stock = {p["id"]: p for p in fetch(request, f"{settings.PRODUCT_URL}/products")}
    return [{"product_id": r["product_id"],
             "product_name": stock.get(r["product_id"], {}).get("name"),
             "stock": stock.get(r["product_id"], {}).get("quantity"),
             "total_sold": r["sold"], "revenue": r["rev"], "cost": r["cst"], "profit": r["pft"]}
            for r in rows]


class OrderReports(APIView):
    @extend_schema(responses=OrderReportSerializer(many=True))
    def get(self, request):
        return Response(OrderReportSerializer(OrderReport.objects.all(), many=True).data)

    @extend_schema(request=ReportInput, responses=OrderReportSerializer)
    def post(self, request):
        report, created = build_report(request)
        report.refresh_from_db()
        return Response(OrderReportSerializer(report).data, status=201 if created else 200)


class OrderReportDetail(APIView):
    @extend_schema(responses=OrderReportSerializer)
    def get(self, request, order_id):
        report = get_object_or_404(OrderReport, order_id=order_id)
        return Response(OrderReportSerializer(report).data)

    def delete(self, request, order_id):
        get_object_or_404(OrderReport, order_id=order_id).delete()
        return Response(status=204)


class ProductReports(APIView):
    @extend_schema(responses=dict)
    def get(self, request):
        return Response(product_totals(request))

    @extend_schema(request=ReportInput, responses=dict)
    def post(self, request):
        report, _ = build_report(request)
        ids = report.products.values_list("product_id", flat=True)
        return Response(product_totals(request, product_id__in=list(ids)), status=201)


class ProductReportDetail(APIView):
    @extend_schema(responses=dict)
    def get(self, request, product_id):
        rows = product_totals(request, product_id=product_id)
        if not rows:
            return Response({"detail": "San pham chua co doanh so"}, status=404)
        return Response(rows[0])

    def delete(self, request, product_id):
        deleted, _ = ProductReport.objects.filter(product_id=product_id).delete()
        return Response(status=204 if deleted else 404)
