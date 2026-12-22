# ไฟล์ accounts/models.py (ฉบับเต็ม ใช้แทนไฟล์เดิม)
import hashlib
import secrets
from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models
from courses.validators import validate_file_size

class User(AbstractUser):
    """โมเดลผู้ใช้ของโปรเจกต์ EduHub"""
    student_code = models.CharField(
        "รหัสนักศึกษา", max_length=10, unique=True,
        null=True, blank=True,
        validators=[RegexValidator(
            r"^[0-9]{10}$", "รหัสนักศึกษาต้องเป็นตัวเลข 10 หลัก"
        )],
    )

def avatar_path(instance, filename: str) -> str:
    """ตั้งชื่อภาพประจำตัวใหม่ ไม่เก็บชื่อไฟล์เดิมของผู้ใช้"""
    suffix = Path(filename).suffix.lower()
    return f"avatars/{uuid4().hex}{suffix}"

class Profile(models.Model):
    """ข้อมูลแนะนำตัวที่ไม่เกี่ยวกับการยืนยันตัวตน"""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="profile",
    )
    bio = models.TextField(
        "แนะนำตัว", max_length=500, blank=True
    )
    avatar = models.ImageField(
        "ภาพประจำตัว", upload_to=avatar_path, blank=True,
        validators=[validate_file_size],
    )

    class Meta:
        verbose_name = "โปรไฟล์"
        verbose_name_plural = "โปรไฟล์ทั้งหมด"

    def __str__(self) -> str:
        return f"โปรไฟล์ของ {self.user}"

class ApiToken(models.Model):
    """โทเค็นสำหรับระบบภายนอก เก็บเฉพาะค่าแฮช"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="api_tokens",
    )
    name = models.CharField("ชื่อระบบ", max_length=100)
    digest = models.CharField(
        max_length=64, unique=True, editable=False
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "โทเค็น API"
        verbose_name_plural = "โทเค็น API ทั้งหมด"

    def __str__(self) -> str:
        return f"{self.name} ({self.user})"

    @staticmethod
    def make_digest(key: str) -> str:
        return hashlib.sha256(key.encode()).hexdigest()

    @classmethod
    def issue(cls, user, name: str) -> str:
        """สร้างโทเค็นและคืนค่าจริงเพียงครั้งเดียว"""
        key = secrets.token_urlsafe(32)
        cls.objects.create(
            user=user, name=name, digest=cls.make_digest(key)
        )
        return key
