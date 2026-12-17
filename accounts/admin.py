# ไฟล์ accounts/admin.py (ฉบับเต็ม ใช้แทนไฟล์เดิม)
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import ApiToken, Profile, User

class ProfileInline(admin.StackedInline):
    model = Profile

@admin.register(User)
class EduHubUserAdmin(UserAdmin):
    list_display = [
        "username", "student_code", "first_name",
        "last_name", "is_staff",
    ]
    search_fields = [*UserAdmin.search_fields, "student_code"]
    fieldsets = [
        *UserAdmin.fieldsets,
        ("ข้อมูลนักศึกษา", {"fields": ["student_code"]}),
    ]
    inlines = [ProfileInline]

@admin.register(ApiToken)
class ApiTokenAdmin(admin.ModelAdmin):
    list_display = ["name", "user", "created_at"]
    list_select_related = ["user"]

    def has_add_permission(self, request) -> bool:
        return False
