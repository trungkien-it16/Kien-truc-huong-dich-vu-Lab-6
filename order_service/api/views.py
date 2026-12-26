from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Order, OrderItem
from .remote import fetch

NEXT_STATUS = {
    "pending": {"paid", "shipping", "completed", "cancelled"},
    "paid": {"shipping", "completed", "cancelled"},
    "shipping": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}
MAX_AMOUNT = 99999999


class Conflict(APIException):
    status_code = 409


class ItemSerializer(serializers.ModelSerializer):
    order_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "order_id", "product_id", "product_name", "quantity",
                  "unit_price", "cost_price", "total_price"]


class LineSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)


class OrderSerializer(serializers.ModelSerializer):
    items = ItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = ["status", "total_amount"]


class NewOrderSerializer(serializers.Serializer):
    customer_name = serializers.CharField(max_length=255)
    customer_email = serializers.EmailField(max_length=255)
    items = LineSerializer(many=True, required=False)


class AddItemsSerializer(serializers.Serializer):
    order_id = serializers.IntegerField(min_value=1)
    product_id = serializers.IntegerField(min_value=1, required=False)
    quantity = serializers.IntegerField(min_value=1, required=False)
    items = LineSerializer(many=True, required=False)


class QuantitySerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)


class StatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.STATUSES)


def validated(serializer_class, request):
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def check_stock(request, product_id, quantity):
    product = fetch(request, f"{settings.PRODUCT_URL}/products/{product_id}")
    if quantity > product["quantity"]:
        raise Conflict(f"{product['name']} chi con {product['quantity']} san pham")
    return product


def require_pending(order):
    if order.status != "pending":
        raise Conflict("Chi sua mat hang khi don dang pending")


def update_total(order):
    total = sum(item.total_price for item in order.items.all())
    if total > MAX_AMOUNT:
        raise Conflict("Tong tien vuot gioi han DECIMAL(10,2)")
    order.total_amount = total
    order.save()


def add_items(request, order, lines):
    wanted = {}
    for line in lines:
        wanted[line["product_id"]] = wanted.get(line["product_id"], 0) + line["quantity"]
    created = []
    for product_id, quantity in wanted.items():
        item = order.items.filter(product_id=product_id).first()
        total_quantity = quantity + (item.quantity if item else 0)
        product = check_stock(request, product_id, total_quantity)
        item = item or OrderItem(order=order, product_id=product_id, product_name=product["name"],
                                 unit_price=product["price"], cost_price=product["cost_price"])
        item.quantity = total_quantity
        item.total_price = round(float(item.unit_price) * total_quantity, 2)
        if item.total_price > MAX_AMOUNT:
            raise Conflict("Thanh tien vuot gioi han DECIMAL(10,2)")
        item.save()
        created.append(item)
    update_total(order)
    return created


class OrderList(APIView):
    @extend_schema(responses=OrderSerializer(many=True))
    def get(self, request):
        orders = Order.objects.prefetch_related("items")
        return Response(OrderSerializer(orders, many=True).data)

    @extend_schema(request=NewOrderSerializer, responses=OrderSerializer)
    @transaction.atomic
    def post(self, request):
        data = validated(NewOrderSerializer, request)
        lines = data.pop("items", [])
        order = Order.objects.create(**data)
        if lines:
            add_items(request, order, lines)
        return Response(OrderSerializer(order).data, status=201)


class OrderDetail(APIView):
    @extend_schema(responses=OrderSerializer)
    def get(self, request, pk):
        return Response(OrderSerializer(get_object_or_404(Order, pk=pk)).data)

    @extend_schema(request=StatusSerializer, responses=OrderSerializer)
    def put(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        status = validated(StatusSerializer, request)["status"]
        if status not in NEXT_STATUS[order.status]:
            raise Conflict(f"Khong the chuyen {order.status} -> {status}")
        if status != "cancelled" and not order.items.exists():
            raise Conflict("Don hang chua co san pham")
        order.status = status
        order.save()
        return Response(OrderSerializer(order).data)

    def delete(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        if order.status != "cancelled":
            raise Conflict("Chi xoa don da huy")
        order.delete()
        return Response(status=204)


class ItemList(generics.ListAPIView):
    queryset = OrderItem.objects.all()
    serializer_class = ItemSerializer

    @extend_schema(request=AddItemsSerializer, responses=ItemSerializer)
    @transaction.atomic
    def post(self, request):
        data = validated(AddItemsSerializer, request)
        order = get_object_or_404(Order, pk=data["order_id"])
        require_pending(order)
        if data.get("items"):
            add_items(request, order, data["items"])
            return Response(OrderSerializer(order).data, status=201)
        line = validated(LineSerializer, request)
        item = add_items(request, order, [line])[0]
        return Response(ItemSerializer(item).data, status=201)


class ItemDetail(APIView):
    @extend_schema(responses=ItemSerializer)
    def get(self, request, pk):
        return Response(ItemSerializer(get_object_or_404(OrderItem, pk=pk)).data)

    @extend_schema(request=QuantitySerializer, responses=ItemSerializer)
    @transaction.atomic
    def put(self, request, pk):
        item = get_object_or_404(OrderItem, pk=pk)
        require_pending(item.order)
        quantity = validated(QuantitySerializer, request)["quantity"]
        check_stock(request, item.product_id, quantity)
        item.quantity = quantity
        item.total_price = item.unit_price * quantity
        if item.total_price > MAX_AMOUNT:
            raise Conflict("Thanh tien vuot gioi han DECIMAL(10,2)")
        item.save()
        update_total(item.order)
        return Response(ItemSerializer(item).data)

    @transaction.atomic
    def delete(self, request, pk):
        item = get_object_or_404(OrderItem, pk=pk)
        require_pending(item.order)
        order = item.order
        item.delete()
        update_total(order)
        return Response(status=204)
