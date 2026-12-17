# ไฟล์ courses/emails.py
from email.headerregistry import Address
from django.conf import settings
from django.core.mail import (
    EmailMessage, EmailMultiAlternatives,
)
from django.template.loader import render_to_string
from .models import Enrollment

def build_contact_email(
    name: str, email: str, topic: str, message: str
) -> EmailMessage:
    sender = Address(name, addr_spec=email)
    return EmailMessage(
        subject=f"[EduHub] {topic}",
        body=f"จาก: {name} ({email})\n\n{message}",
        to=[settings.CONTACT_EMAIL],
        reply_to=[str(sender)],
    )

def build_enrollment_email(
    enrollment: Enrollment,
) -> EmailMultiAlternatives:
    course, student = enrollment.course, enrollment.student
    context = {
        "course": course, "student": student,
        "course_url": (
            settings.SITE_URL + course.get_absolute_url()
        ),
    }
    folder = "courses/email/enrollment"
    text = render_to_string(f"{folder}.txt", context)
    message = EmailMultiAlternatives(
        subject=f"ยืนยันการลงทะเบียน {course.code}",
        body=text.strip(),
        to=[student.email],
    )
    html = render_to_string(f"{folder}.html", context)
    message.attach_alternative(html, "text/html")
    return message
