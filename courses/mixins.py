# ไฟล์ courses/mixins.py
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404

from .models import Course

class PageTitleMixin:
    """ส่งชื่อหน้าเว็บไปยังเทมเพลต"""
    page_title = ""

    def get_page_title(self) -> str:
        return self.page_title

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.get_page_title()
        return context

class SearchMixin:
    """กรองข้อมูลด้วยคำค้นหาจากพารามิเตอร์ q"""
    search_fields: list[str] = []

    def get_queryset(self):
        queryset = super().get_queryset()
        self.keyword = self.request.GET.get("q", "").strip()
        if self.keyword:
            condition = Q()
            for field in self.search_fields:
                condition |= Q(
                    **{f"{field}__icontains": self.keyword}
                )
            queryset = queryset.filter(condition)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["keyword"] = self.keyword
        return context

class CourseManagerMixin(PermissionRequiredMixin):
    """ต้องมีสิทธิ์ และเป็นผู้ดูแลรายวิชาที่ระบุใน URL"""

    def has_permission(self) -> bool:
        if not super().has_permission():
            return False
        course = get_object_or_404(
            Course, pk=self.kwargs["course_id"]
        )
        return course.is_managed_by(self.request.user)
