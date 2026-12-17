# ไฟล์ courses/management/commands/seed_courses.py
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from courses.models import (
    Category, Course, CourseSyllabus, Enrollment, Tag,
)

CATEGORIES = {
    "software": "วิศวกรรมซอฟต์แวร์",
    "data": "วิทยาการข้อมูล",
    "network": "ระบบและเครือข่าย",
}
TAGS = {
    "python": "Python", "web": "Web",
    "database": "Database", "network": "Network",
}
# รหัส, ชื่อ, หน่วยกิต, ระดับ, ค่าธรรมเนียม, หมวดหมู่, ป้ายกำกับ
COURSES = [
    ("CS201", "โครงสร้างข้อมูลและอัลกอริทึม",
     3, "BG", 1500, "software", ["python"]),
    ("CS202", "การพัฒนาโปรแกรมขั้นสูง",
     3, "IN", 1800, "software", ["python", "web"]),
    ("CS203", "ระบบจัดการฐานข้อมูล",
     3, "IN", 1800, "data", ["database"]),
    ("CS204", "ระบบเครือข่ายคอมพิวเตอร์",
     3, "IN", 1500, "network", ["network"]),
    ("CS301", "การเรียนรู้ของเครื่อง",
     3, "AD", 2400, "data", ["python"]),
    ("CS302", "ความมั่นคงปลอดภัยไซเบอร์",
     3, "AD", 2400, "network", ["network", "web"]),
    ("CS303", "สัมมนาวิทยาการคอมพิวเตอร์",
     1, "AD", 600, None, []),
    ("CS304", "การพัฒนาเว็บแอปพลิเคชัน",
     4, "AD", 2200, "software", ["python", "web", "database"]),
]
STUDENTS = {
    "student01": "สมชาย", "student02": "สมหญิง",
    "student03": "วิชัย", "student04": "มาลี",
}
# ผู้ใช้, รหัสวิชา, ผลการเรียน (ค่าว่าง = ยังไม่ประกาศผล)
ENROLLMENTS = [
    ("student01", "CS201", "A"), ("student01", "CS202", "B+"),
    ("student02", "CS201", "B"), ("student02", "CS202", "A"),
    ("student02", "CS203", ""), ("student03", "CS202", ""),
    ("student03", "CS304", ""), ("student04", "CS304", "A"),
]

class Command(BaseCommand):
    help = "สร้างข้อมูลตัวอย่างของโปรเจกต์ EduHub"

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        cats = {
            slug: Category.objects.update_or_create(
                slug=slug, defaults={"name": name})[0]
            for slug, name in CATEGORIES.items()
        }
        tags = {
            slug: Tag.objects.update_or_create(
                slug=slug, defaults={"name": name})[0]
            for slug, name in TAGS.items()
        }
        for code, title, cr, level, fee, cat, names in COURSES:
            course, _ = Course.objects.update_or_create(
                code=code,
                defaults={
                    "title": title, "credits": cr,
                    "level": level, "tuition_fee": fee,
                    "category": cats.get(cat),
                    "is_active": code != "CS303",
                },
            )
            course.tags.set([tags[name] for name in names])
        CourseSyllabus.objects.update_or_create(
            course=Course.objects.get(code="CS202"),
            defaults={
                "objectives": "พัฒนาเว็บแอปด้วย Django ได้",
                "grading_policy": "งาน 60% สอบ 40%",
            },
        )
        for username, first_name in STUDENTS.items():
            User.objects.get_or_create(
                username=username,
                defaults={"first_name": first_name},
            )
        for username, code, grade in ENROLLMENTS:
            Enrollment.objects.update_or_create(
                student=User.objects.get(username=username),
                course=Course.objects.get(code=code),
                defaults={"grade": grade},
            )
        self.stdout.write(self.style.SUCCESS(
            f"รายวิชา {Course.objects.count()} รายการ "
            f"การลงทะเบียน {Enrollment.objects.count()} รายการ"
        ))
