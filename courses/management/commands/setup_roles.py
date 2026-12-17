# ไฟล์ courses/management/commands/setup_roles.py
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from courses.models import Course

TEACHER = ["add_course", "change_course", "add_coursematerial"]
GROUPS = {
    "ผู้สอน": TEACHER,
    "ผู้ดูแลหลักสูตร": [
        *TEACHER, "delete_course", "manage_all_courses",
    ],
}
USERS = {
    "teacher01": "ผู้สอน", "teacher02": "ผู้สอน",
    "manager01": "ผู้ดูแลหลักสูตร",
}

class Command(BaseCommand):
    help = "สร้างกลุ่มผู้ใช้และกำหนดสิทธิ์ของ EduHub"

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        for name, codenames in GROUPS.items():
            group, _ = Group.objects.get_or_create(name=name)
            group.permissions.set(Permission.objects.filter(
                content_type__app_label="courses",
                codename__in=codenames,
            ))
            count = group.permissions.count()
            self.stdout.write(f"{name}: {count} สิทธิ์")
        for username, name in USERS.items():
            user, created = User.objects.get_or_create(
                username=username
            )
            if created:
                user.set_unusable_password()
                user.save()
            user.groups.add(Group.objects.get(name=name))
        Course.objects.filter(code="CS202").update(
            instructor=User.objects.get(username="teacher01")
        )
