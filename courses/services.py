# ไฟล์ courses/services.py (ฉบับเต็ม)
import logging
from functools import partial
from django.db import transaction
from .models import Course, Enrollment
from .tasks import send_enrollment_email

logger = logging.getLogger(__name__)

class CourseClosedError(Exception):
    """รายวิชาไม่เปิดให้ลงทะเบียน"""

@transaction.atomic
def enroll_in_courses(student, codes: list[str]) -> int:
    for code in sorted(codes):
        course = (
            Course.objects.select_for_update().get(code=code)
        )
        if not course.is_active:
            logger.warning(
                "enroll_closed course=%s user_id=%s",
                code, student.pk,
            )
            raise CourseClosedError(f"{code} ไม่เปิดสอน")
        enrollment = Enrollment.objects.create(
            course=course, student=student
        )
        logger.info(
            "enrolled course=%s user_id=%s", code, student.pk
        )
        transaction.on_commit(partial(
            send_enrollment_email.enqueue, enrollment.pk
        ))
    return len(codes)
