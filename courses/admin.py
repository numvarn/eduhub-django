# ไฟล์ courses/admin.py (ฉบับเต็ม ใช้แทนรุ่นเริ่มต้น)
from django.contrib import admin
from django.db.models import Count
from .models import (
    Category, Course, CourseSyllabus, Enrollment, Tag,
)

class CourseSyllabusInline(admin.StackedInline):
    model = CourseSyllabus
    extra = 0

class EnrollmentInline(admin.TabularInline):
    model = Enrollment
    extra = 1
    autocomplete_fields = ["student"]
    readonly_fields = ["enrolled_at"]

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = [
        "code", "title", "category", "level",
        "credits", "student_count", "is_active",
    ]
    list_editable = ["is_active"]
    list_filter = ["is_active", "level", "category"]
    list_select_related = ["category"]
    list_per_page = 20
    search_fields = ["code", "title"]
    filter_horizontal = ["tags"]
    readonly_fields = ["total_hours", "created_at"]
    fieldsets = [
        ("ข้อมูลรายวิชา", {
            "fields": [
                ("code", "title"), "category", "tags", "cover",
            ],
        }),
        ("การจัดการเรียนการสอน", {
            "fields": [
                ("credits", "level"), "tuition_fee", "is_active",
                "total_hours", "created_at",
            ],
        }),
    ]
    inlines = [CourseSyllabusInline, EnrollmentInline]
    actions = ["close_courses"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _student_count=Count("students")
        )

    def get_changeform_initial_data(self, request):
        initial = {
            "credits": 3, "level": Course.Level.BEGINNER,
            "tuition_fee": 0, "is_active": True,
        }
        return initial | super().get_changeform_initial_data(
            request
        )

    @admin.display(
        description="จำนวนนักศึกษา", ordering="_student_count"
    )
    def student_count(self, obj) -> int:
        return obj._student_count

    @admin.action(
        description="ปิดการเปิดสอนรายวิชาที่เลือก",
        permissions=["change"],
    )
    def close_courses(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(
            request, f"ปิดการเปิดสอนแล้ว {updated} รายวิชา"
        )

@admin.register(Category, Tag)
class NameSlugAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    search_fields = ["name", "slug"]

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = [
        "student", "course", "grade", "enrolled_at",
    ]
    list_filter = ["grade", "course"]
    list_select_related = ["student", "course"]
    search_fields = ["student__username", "course__code"]
    autocomplete_fields = ["student", "course"]
    date_hierarchy = "enrolled_at"
