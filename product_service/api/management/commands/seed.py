from django.core.management.base import BaseCommand

from api.models import Product


class Command(BaseCommand):
    def handle(self, *args, **options):
        data = [("Bàn phím cơ", 850000, 600000, 20), ("Chuột không dây", 320000, 200000, 35),
                ("Tai nghe Bluetooth", 690000, 450000, 15), ("Màn hình 24 inch", 2900000, 2300000, 8),
                ("USB 64GB", 150000, 90000, 50)]
        for name, price, cost, quantity in data:
            Product.objects.get_or_create(
                name=name, defaults={"price": price, "cost_price": cost, "quantity": quantity})
        self.stdout.write("Da tao san pham mau")
