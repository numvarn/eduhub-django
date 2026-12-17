# ไฟล์ courses/tasks.py
from datetime import timedelta

from django.tasks import task
from django.utils import timezone

from .emails import (
    build_contact_email, build_enrollment_email,
)
from .models import Course, Enrollment

MAX_ATTEMPTS = 3

@task
def count_students(course_id: int) -> dict:
    """สรุปจำนวนนักศึกษาของรายวิชา"""
    course = Course.objects.get(pk=course_id)
    return {
        "code": course.code,
        "students": course.students.count(),
    }

@task(queue_name="emails")
def send_contact_email(
    name: str, email: str, topic: str, message: str
) -> int:
    """ส่งข้อความจากหน้าติดต่อไปยังสาขาวิชา"""
    mail = build_contact_email(name, email, topic, message)
    return mail.send()

@task(queue_name="emails", priority=10)
def send_enrollment_email(
    enrollment_id: int, attempt: int = 1
) -> str:
    """ส่งอีเมลยืนยันการลงทะเบียนเพียงครั้งเดียว"""
    enrollment = Enrollment.objects.select_related(
        "course", "student"
    ).filter(pk=enrollment_id, notified_at=None).first()
    if enrollment is None or not enrollment.student.email:
        return "skipped"
    try:
        build_enrollment_email(enrollment).send()
    except OSError:
        if attempt >= MAX_ATTEMPTS:
            raise
        delay = timedelta(minutes=5 * attempt)
        send_enrollment_email.using(
            run_after=timezone.now() + delay
        ).enqueue(enrollment_id, attempt=attempt + 1)
        return "retry"
    enrollment.notified_at = timezone.now()
    enrollment.save(update_fields=["notified_at"])
    return "sent"
