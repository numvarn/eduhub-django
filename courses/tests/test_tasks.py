# ไฟล์ courses/tests/test_tasks.py
from unittest.mock import patch
from django.core import mail
from django.test import override_settings
from courses.models import Enrollment
from courses.tasks import send_enrollment_email
from .base import CourseTestCase

DUMMY = {"default": {
    "BACKEND": "django.tasks.backends.dummy.DummyBackend",
    "QUEUES": ["default", "emails"],
}}
SEND = "courses.tasks.build_enrollment_email"

@override_settings(TASKS=DUMMY)
class EnrollmentEmailTests(CourseTestCase):
    def setUp(self):
        self.enrollment = Enrollment.objects.create(
            course=self.course, student=self.student
        )

    def test_email_is_never_sent_twice(self):
        pk = self.enrollment.pk
        self.assertEqual(
            send_enrollment_email.call(pk), "sent"
        )
        self.assertEqual(
            send_enrollment_email.call(pk), "skipped"
        )
        self.assertEqual(len(mail.outbox), 1)

    def test_retries_when_mail_server_is_down(self):
        with patch(SEND) as build:
            build.return_value.send.side_effect = OSError
            result = send_enrollment_email.call(
                self.enrollment.pk
            )
        self.assertEqual(result, "retry")
        self.enrollment.refresh_from_db()
        self.assertIsNone(self.enrollment.notified_at)

    def test_gives_up_after_last_attempt(self):
        with patch(SEND) as build:
            build.return_value.send.side_effect = OSError
            with self.assertRaises(OSError):
                send_enrollment_email.call(
                    self.enrollment.pk, attempt=3
                )
