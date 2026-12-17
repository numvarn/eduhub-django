# ไฟล์ courses/tests/base.py (ข้อมูลกลางของชุดทดสอบ)
from io import StringIO
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from courses.models import Category, Course

class CourseTestCase(TestCase):
    """เตรียมหมวดหมู่ รายวิชา และผู้ใช้ครบทุกบทบาท"""

    @classmethod
    def setUpTestData(cls):
        call_command("setup_roles", stdout=StringIO())
        User = get_user_model()
        cls.teacher = User.objects.get(username="teacher01")
        cls.other_teacher = User.objects.get(
            username="teacher02"
        )
        cls.manager = User.objects.get(username="manager01")
        cls.student = User.objects.create_user(
            "student", email="student@example.com",
            password="Lamduan-2569", first_name="สมชาย",
        )
        cls.category = Category.objects.create(
            name="วิศวกรรมซอฟต์แวร์", slug="software"
        )
        cls.course = cls.make_course("CS202")

    @classmethod
    def make_course(cls, code: str, **kwargs) -> Course:
        defaults = {
            "title": f"วิชา {code}", "credits": 3,
            "category": cls.category, "is_active": True,
            "instructor": cls.teacher,
        }
        return Course.objects.create(
            code=code, **defaults | kwargs
        )
