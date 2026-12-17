# ไฟล์ courses/tests/test_models.py
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from courses.models import Enrollment
from .base import CourseTestCase

class CourseModelTests(CourseTestCase):
    def test_total_hours_is_generated(self):
        self.assertEqual(self.course.total_hours, 45)

    def test_is_managed_by_each_role(self):
        cases = [
            (self.teacher, True), (self.other_teacher, False),
            (self.manager, True), (self.student, False),
        ]
        for user, expected in cases:
            with self.subTest(user=user.username):
                self.assertIs(
                    self.course.is_managed_by(user), expected
                )

    def test_anonymous_never_manages_unassigned_course(self):
        course = self.make_course("CS299", instructor=None)
        self.assertIs(
            course.is_managed_by(AnonymousUser()), False
        )

    def test_student_enrolls_only_once(self):
        Enrollment.objects.create(
            course=self.course, student=self.student
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Enrollment.objects.create(
                    course=self.course, student=self.student
                )
        self.assertEqual(Enrollment.objects.count(), 1)
