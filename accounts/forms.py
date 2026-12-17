# ไฟล์ accounts/forms.py
from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm, UserCreationForm,
)
from courses.forms import BootstrapFormMixin
from .models import Profile, User

class LoginForm(BootstrapFormMixin, AuthenticationForm):
    """ฟอร์มเข้าสู่ระบบที่ใช้รูปแบบของ Bootstrap 5"""

class SignUpForm(BootstrapFormMixin, UserCreationForm):
    error_messages = {
        "password_mismatch": "รหัสผ่านทั้งสองช่องไม่ตรงกัน",
    }

    class Meta:
        model = User
        fields = [
            "username", "first_name", "last_name",
            "email", "student_code",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ["first_name", "last_name", "email"]:
            self.fields[name].required = True
        self.fields["username"].help_text = (
            "ใช้ตัวอักษร ตัวเลข และเครื่องหมาย @ . + - _ เท่านั้น"
        )
        self.fields["password1"].help_text = (
            "อย่างน้อย 8 ตัวอักษร และต้องไม่ใช่รหัสที่คาดเดาง่าย"
        )
        self.fields["password2"].help_text = ""

class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["bio", "avatar"]
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}
