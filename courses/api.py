# ไฟล์ courses/api.py
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.forms.models import model_to_dict
from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from ninja import PatchDict, Router, Status
from ninja.errors import HttpError
from ninja.pagination import PageNumberPagination, paginate
from accounts.auth import TokenAuth
from .forms import CourseForm
from .models import Course
from .schemas import CourseIn, CourseOut

router = Router(tags=["รายวิชา"])

def visible_courses():
    return Course.objects.select_related(
        "category"
    ).prefetch_related("tags")

@router.get("", response=list[CourseOut])
@paginate(PageNumberPagination, page_size=5)
def list_courses(
    request: HttpRequest, q: str = "", level: str | None = None
):
    """ค้นหารายวิชาที่เปิดสอน แบ่งหน้าละ 5 รายการ"""
    q = q.strip()
    courses = visible_courses().filter(is_active=True)
    if q:
        courses = courses.filter(
            Q(code__icontains=q) | Q(title__icontains=q)
        )
    if level:
        courses = courses.filter(level=level)
    return courses

@router.get("/{code}", response=CourseOut)
def get_course(request: HttpRequest, code: str):
    """อ่านข้อมูลรายวิชาจากรหัสวิชา"""
    return get_object_or_404(
        visible_courses(), code__iexact=code
    )

def save_course(data: dict, instance: Course) -> Course:
    """ใช้กฎตรวจสอบชุดเดียวกับฟอร์มบนหน้าเว็บ"""
    form = CourseForm(data, instance=instance)
    if not form.is_valid():
        raise ValidationError(form.errors.as_data())
    return form.save()

def get_managed_course(user, code: str, perm: str) -> Course:
    course = get_object_or_404(visible_courses(), code=code)
    allowed = (
        user.has_perm(perm) and course.is_managed_by(user)
    )
    if not allowed:
        raise HttpError(403, "ไม่มีสิทธิ์จัดการรายวิชานี้")
    return course

@router.post("", response={201: CourseOut}, auth=TokenAuth())
def create_course(request: HttpRequest, payload: CourseIn):
    """เพิ่มรายวิชาใหม่"""
    user = request.auth
    if not user.has_perm("courses.add_course"):
        raise HttpError(403, "ไม่มีสิทธิ์เพิ่มรายวิชา")
    course = Course(instructor=user)
    return Status(201, save_course(payload.dict(), course))

@router.patch("/{code}", response=CourseOut, auth=TokenAuth())
def update_course(
    request: HttpRequest, code: str,
    payload: PatchDict[CourseIn],
):
    """แก้ไขเฉพาะฟิลด์ที่ส่งมา"""
    course = get_managed_course(
        request.auth, code, "courses.change_course"
    )
    data = model_to_dict(course, exclude=["cover"])
    data["tags"] = [tag.pk for tag in course.tags.all()]
    save_course(data | payload, course)
    return get_object_or_404(visible_courses(), pk=course.pk)

@router.delete(
    "/{code}", response={204: None}, auth=TokenAuth()
)
def delete_course(request: HttpRequest, code: str):
    """ลบรายวิชาที่ยังไม่มีผู้ลงทะเบียน"""
    course = get_managed_course(
        request.auth, code, "courses.delete_course"
    )
    if course.students.exists():
        raise HttpError(
            409, "มีผู้ลงทะเบียนแล้ว ให้ปิดการสอนแทนการลบ"
        )
    course.delete()
    return Status(204, None)
