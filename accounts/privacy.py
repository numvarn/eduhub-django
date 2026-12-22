# ไฟล์ accounts/privacy.py
from courses.models import Course, Enrollment

def _iso(value) -> str | None:
    """แปลงวันเวลาเป็นข้อความ หรือ None เมื่อไม่มีค่า"""
    return value.isoformat() if value else None

def export_personal_data(user) -> dict:
    """รวบรวมข้อมูลส่วนบุคคลของผู้ใช้ 1 คนตามตารางที่ 9.6"""
    profile = getattr(user, "profile", None)
    enrollments = Enrollment.objects.filter(
        student=user
    ).select_related("course").order_by("course__code")
    teaching = Course.objects.filter(
        instructor=user
    ).order_by("code").values_list("code", flat=True)
    return {
        "username": user.username,
        "name": user.get_full_name(),
        "email": user.email,
        "student_code": user.student_code,
        "date_joined": _iso(user.date_joined),
        "last_login": _iso(user.last_login),
        "bio": profile.bio if profile else "",
        "avatar": profile.avatar.name if profile else "",
        "enrollments": [
            {"course": e.course.code, "grade": e.grade}
            for e in enrollments
        ],
        "teaching": list(teaching),
    }
