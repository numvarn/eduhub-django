# ไฟล์ accounts/management/commands/create_token.py
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from accounts.models import ApiToken

class Command(BaseCommand):
    help = "ออกโทเค็น API ให้ผู้ใช้"

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("name")

    def handle(self, *args, **options):
        User = get_user_model()
        user = User.objects.get(username=options["username"])
        key = ApiToken.issue(user, options["name"])
        self.stdout.write(key)
