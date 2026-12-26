from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand

from api.models import User


class Command(BaseCommand):
    def handle(self, *args, **options):
        User.objects.get_or_create(user_name="admin", defaults={"password": make_password("123456")})
        self.stdout.write("Tai khoan mau: admin / 123456")
