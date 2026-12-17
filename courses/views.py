# ไฟล์ courses/views.py
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import IntegrityError
from django.db.models import Count, Sum
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.decorators.http import require_safe
from django.views.generic import (
    CreateView, DeleteView, DetailView, FormView, ListView,
    TemplateView, UpdateView,
)

from .forms import ContactForm, CourseForm, CourseMaterialForm
from .htmx import (
    HtmxLoginRequiredMixin, HtmxPartialMixin, is_htmx,
)
from .mixins import (
    CourseManagerMixin, PageTitleMixin, SearchMixin,
)
from .models import Category, Course, CourseMaterial
from .services import CourseClosedError, enroll_in_courses
from .tasks import send_contact_email

class HomeView(TemplateView):
    template_name = "courses/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["summary"] = Course.objects.filter(
            is_active=True
        ).aggregate(total=Count("id"), credits=Sum("credits"))
        ids = self.request.session.get("recent_courses", [])
        found = Course.objects.in_bulk(ids)
        context["recent_courses"] = [
            found[pk] for pk in ids if pk in found
        ]
        return context

class CourseListView(
    HtmxPartialMixin, PageTitleMixin, SearchMixin, ListView
):
    queryset = Course.objects.filter(
        is_active=True
    ).select_related("category")
    template_name = "courses/course_list.html"
    context_object_name = "courses"
    paginate_by = 3
    page_title = "รายการรายวิชาทั้งหมด"
    search_fields = ["code", "title"]

class CategoryCourseListView(CourseListView):
    def get_queryset(self):
        self.category = get_object_or_404(
            Category, slug=self.kwargs["slug"]
        )
        return super().get_queryset().filter(
            category=self.category
        )

    def get_page_title(self) -> str:
        return f"รายวิชาในหมวดหมู่{self.category.name}"

class CourseDetailView(DetailView):
    queryset = Course.objects.select_related(
        "category", "syllabus"
    ).prefetch_related("tags", "materials")
    template_name = "courses/course_detail.html"
    context_object_name = "course"
    pk_url_kwarg = "course_id"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        self.remember_course()
        user = self.request.user
        context["can_manage"] = self.object.is_managed_by(user)
        context["is_enrolled"] = (
            user.is_authenticated and
            self.object.students.filter(pk=user.pk).exists()
        )
        return context

    def remember_course(self) -> None:
        """จำรายวิชาที่เปิดดูล่าสุดไม่เกิน 3 รายการ"""
        session = self.request.session
        recent = session.get("recent_courses", [])
        others = [pk for pk in recent if pk != self.object.pk]
        recent = [self.object.pk, *others]
        session["recent_courses"] = recent[:3]

@require_safe
def course_by_code(
    request: HttpRequest, code: str
) -> HttpResponse:
    course = get_object_or_404(Course, code__iexact=code)
    return redirect(course)

class CourseToggleView(CourseManagerMixin, View):
    """สลับสถานะเปิดสอนของรายวิชา รับเฉพาะเมธอด POST"""
    permission_required = "courses.change_course"

    def post(
        self, request: HttpRequest, course_id: int
    ) -> HttpResponse:
        course = get_object_or_404(Course, pk=course_id)
        if not course.is_active and course.category is None:
            messages.error(
                request, "เปิดสอนไม่ได้ กรุณาระบุหมวดหมู่ก่อน"
            )
            return redirect(course)
        course.is_active = not course.is_active
        course.save(update_fields=["is_active"])
        status = "เปิด" if course.is_active else "ปิด"
        messages.success(request, f"{status}การสอนเรียบร้อยแล้ว")
        return redirect(course)

class CourseFormMixin(PageTitleMixin):
    """ค่าที่ใช้ร่วมกันของฟอร์มเพิ่มและฟอร์มแก้ไข"""
    model = Course
    form_class = CourseForm
    template_name = "courses/course_form.html"

class CourseCreateView(
    PermissionRequiredMixin, SuccessMessageMixin,
    CourseFormMixin, CreateView,
):
    permission_required = "courses.add_course"
    page_title = "เพิ่มรายวิชาใหม่"
    success_message = "เพิ่มรายวิชา %(code)s เรียบร้อยแล้ว"
    initial = {
        "credits": 3, "level": Course.Level.BEGINNER,
        "tuition_fee": 0, "is_active": True,
    }

    def form_valid(self, form):
        form.instance.instructor = self.request.user
        return super().form_valid(form)

class CourseUpdateView(
    CourseManagerMixin, SuccessMessageMixin,
    CourseFormMixin, UpdateView,
):
    permission_required = "courses.change_course"
    pk_url_kwarg = "course_id"
    success_message = "บันทึกการแก้ไข %(code)s เรียบร้อยแล้ว"

    def get_page_title(self) -> str:
        return f"แก้ไข {self.object}"

class CourseDeleteView(
    CourseManagerMixin, SuccessMessageMixin, DeleteView
):
    permission_required = "courses.delete_course"
    model = Course
    template_name = "courses/course_confirm_delete.html"
    pk_url_kwarg = "course_id"
    success_url = reverse_lazy("courses:list")
    success_message = "ลบรายวิชาเรียบร้อยแล้ว"

class ContactView(
    PageTitleMixin, SuccessMessageMixin, FormView
):
    form_class = ContactForm
    template_name = "courses/contact.html"
    page_title = "ติดต่อสาขาวิชา"
    success_url = reverse_lazy("contact")
    success_message = "ได้รับข้อความของ %(name)s แล้ว"

    def form_valid(self, form):
        data = dict(form.cleaned_data)
        data["topic"] = ContactForm.TOPICS[data["topic"]]
        send_contact_email.enqueue(**data)
        return super().form_valid(form)

class MaterialCreateView(
    CourseManagerMixin, SuccessMessageMixin,
    PageTitleMixin, CreateView,
):
    permission_required = "courses.add_coursematerial"
    model = CourseMaterial
    form_class = CourseMaterialForm
    template_name = "courses/course_form.html"
    success_message = "อัปโหลด %(title)s เรียบร้อยแล้ว"

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)
        self.course = get_object_or_404(
            Course, pk=kwargs["course_id"]
        )

    def form_valid(self, form):
        form.instance.course = self.course
        return super().form_valid(form)

    def get_page_title(self) -> str:
        return f"เพิ่มเอกสารของ {self.course.code}"

    def get_success_url(self) -> str:
        return self.course.get_absolute_url()

@login_required
@require_safe
def my_courses(request: HttpRequest) -> HttpResponse:
    enrollments = request.user.enrollment_set.select_related(
        "course"
    ).order_by("course__code")
    return render(
        request, "courses/my_courses.html",
        {"enrollments": enrollments},
    )

class EnrollView(HtmxLoginRequiredMixin, View):
    """ลงทะเบียนเรียนให้ผู้ใช้ที่เข้าสู่ระบบอยู่"""
    http_method_names = ["post"]
    levels = {
        "success": messages.SUCCESS,
        "warning": messages.WARNING, "danger": messages.ERROR,
    }

    def enroll(self, course: Course) -> tuple[str, str]:
        try:
            enroll_in_courses(self.request.user, [course.code])
        except CourseClosedError as error:
            return "danger", str(error)
        except IntegrityError:
            return "warning", "ลงทะเบียนวิชานี้ไว้แล้ว"
        return "success", f"ลงทะเบียน {course} แล้ว"

    def post(
        self, request: HttpRequest, course_id: int
    ) -> HttpResponse:
        course = get_object_or_404(Course, pk=course_id)
        level, text = self.enroll(course)
        if is_htmx(request):
            return render(
                request,
                "courses/course_detail.html#enroll-box",
                {
                    "course": course, "enroll_text": text,
                    "enroll_level": level,
                    "is_enrolled": level != "danger",
                },
            )
        messages.add_message(request, self.levels[level], text)
        return redirect("courses:my")

@require_safe
def course_json(request: HttpRequest) -> JsonResponse:
    courses = Course.objects.filter(is_active=True).values(
        "code", "title", "credits", "tuition_fee"
    )
    return JsonResponse({
        "count": len(courses), "items": list(courses),
    })
