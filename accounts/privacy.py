# ไฟล์ accounts/privacy.py
from courses.models import Enrollment

def export_personal_data(user) -> dict:
    """รวบรวมข้อมูลส่วนบุคคลของผู้ใช้ 1 คน"""
    profile = getattr(user, "profile", None)
    enrollments = Enrollment.objects.filter(
        student=user
    ).select_related("course").order_by("course__code")
    return {
        "username": user.username,
        "name": user.get_full_name(),
        "email": user.email,
        "student_code": user.student_code,
        "bio": profile.bio if profile else "",
        "enrollments": [
            {"course": e.course.code, "grade": e.grade}
            for e in enrollments
        ],
    }
