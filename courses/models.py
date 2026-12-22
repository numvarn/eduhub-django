# ไฟล์ courses/models.py (ฉบับเต็ม เพิ่มความสัมพันธ์ครบ 3 รูปแบบ)
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.db import models
from django.db.models import F
from django.urls import reverse
from .validators import (
    validate_document, validate_file_size,
    validate_pdf_signature, validate_zip_signature,
)

def material_path(instance, filename: str) -> str:
    """สร้างชื่อไฟล์ใหม่ที่ไม่ซ้ำกัน แยกโฟลเดอร์ตามรายวิชา"""
    suffix = Path(filename).suffix.lower()
    folder = f"materials/{instance.course.code}"
    return f"{folder}/{uuid4().hex}{suffix}"

def cover_path(instance, filename: str) -> str:
    """ตั้งชื่อภาพใหม่ ไม่เก็บชื่อไฟล์เดิมของผู้ใช้"""
    suffix = Path(filename).suffix.lower()
    return f"covers/{uuid4().hex}{suffix}"

class Category(models.Model):
    name = models.CharField("ชื่อหมวดหมู่", max_length=100)
    slug = models.SlugField(unique=True)

    def __str__(self) -> str:
        return self.name

    class Meta:
        verbose_name = "หมวดหมู่"
        verbose_name_plural = "หมวดหมู่ทั้งหมด"

class Tag(models.Model):
    name = models.CharField(
        "ป้ายกำกับ", max_length=50, unique=True
    )
    slug = models.SlugField(unique=True)

    def __str__(self) -> str:
        return self.name

    class Meta:
        verbose_name = "ป้ายกำกับ"
        verbose_name_plural = "ป้ายกำกับทั้งหมด"

class Course(models.Model):
    class Level(models.TextChoices):
        BEGINNER = "BG", "ระดับพื้นฐาน"
        INTERMEDIATE = "IN", "ระดับกลาง"
        ADVANCED = "AD", "ระดับขั้นสูง"

    code = models.CharField(
        "รหัสวิชา", max_length=10, unique=True
    )
    title = models.CharField("ชื่อรายวิชา", max_length=150)
    credits = models.PositiveSmallIntegerField(
        "หน่วยกิต", db_default=3
    )
    level = models.CharField(
        "ระดับ", max_length=2, choices=Level,
        db_default=Level.BEGINNER,
    )
    tuition_fee = models.DecimalField(
        "ค่าธรรมเนียม", max_digits=8, decimal_places=2,
        db_default=0,
    )
    total_hours = models.GeneratedField(
        expression=F("credits") * 15,
        output_field=models.PositiveIntegerField(),
        db_persist=True,
    )
    is_active = models.BooleanField("เปิดสอน", db_default=True)
    # Many-to-One: หลายรายวิชาสังกัดหนึ่งหมวดหมู่
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT,
        null=True, blank=True, related_name="courses",
    )
    # Many-to-Many แบบตรงกับ Tag
    tags = models.ManyToManyField(
        Tag, blank=True, related_name="courses"
    )
    # Many-to-Many ผ่านโมเดลตัวกลาง Enrollment
    students = models.ManyToManyField(
        settings.AUTH_USER_MODEL, through="Enrollment",
        related_name="enrolled_courses",
    )
    cover = models.ImageField(
        "ภาพหน้าปก", upload_to=cover_path, blank=True,
        validators=[validate_file_size],
    )
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, verbose_name="ผู้สอน",
        related_name="taught_courses",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code"]
        verbose_name = "รายวิชา"
        verbose_name_plural = "รายวิชาทั้งหมด"
        permissions = [
            ("manage_all_courses", "จัดการรายวิชาได้ทุกวิชา"),
        ]

    def __str__(self) -> str:
        return f"{self.code} - {self.title}"

    def get_absolute_url(self) -> str:
        return reverse(
            "courses:detail", kwargs={"course_id": self.pk}
        )

    def is_managed_by(self, user) -> bool:
        """ผู้ใช้เป็นผู้สอนหรือมีสิทธิ์จัดการได้ทุกวิชา"""
        if not user.is_authenticated:
            return False
        if user.has_perm("courses.manage_all_courses"):
            return True
        return self.instructor_id == user.pk

class CourseMaterial(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE,
        related_name="materials",
    )
    title = models.CharField("ชื่อเอกสาร", max_length=150)
    file = models.FileField(
        "ไฟล์", upload_to=material_path,
        validators=[
            validate_document, validate_file_size,
            validate_pdf_signature, validate_zip_signature,
        ],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]
        verbose_name = "เอกสารประกอบการสอน"
        verbose_name_plural = "เอกสารประกอบการสอนทั้งหมด"

    def __str__(self) -> str:
        return self.title

    @property
    def file_size(self) -> int | None:
        """ขนาดไฟล์เป็นไบต์ หรือ None เมื่อไม่พบไฟล์"""
        try:
            return self.file.size
        except FileNotFoundError:
            return None

class CourseSyllabus(models.Model):
    # One-to-One: หนึ่งรายวิชามีประมวลรายวิชาได้หนึ่งชุด
    course = models.OneToOneField(
        Course, on_delete=models.CASCADE,
        related_name="syllabus",
    )
    objectives = models.TextField("วัตถุประสงค์การเรียนรู้")
    grading_policy = models.TextField("เกณฑ์การวัดและประเมินผล")

    class Meta:
        verbose_name = "ประมวลรายวิชา"
        verbose_name_plural = "ประมวลรายวิชาทั้งหมด"

    def __str__(self) -> str:
        return f"ประมวลรายวิชา {self.course.code}"

class Enrollment(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)
    grade = models.CharField(max_length=2, blank=True)
    notified_at = models.DateTimeField(
        "ส่งอีเมลยืนยันเมื่อ", null=True, blank=True,
        editable=False,
    )

    class Meta:
        verbose_name = "การลงทะเบียน"
        verbose_name_plural = "การลงทะเบียนทั้งหมด"
        constraints = [
            models.UniqueConstraint(
                fields=["course", "student"],
                name="unique_course_student",
            )
        ]

    def __str__(self) -> str:
        return f"{self.student} - {self.course.code}"
