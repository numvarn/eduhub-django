# ไฟล์ courses/tests/test_services.py
from courses.services import (
    CourseClosedError, enroll_in_courses,
)
from .base import CourseTestCase

class EnrollServiceTests(CourseTestCase):
    def test_closed_course_is_logged_and_rolled_back(self):
        self.make_course("CS303", is_active=False)
        with self.assertLogs("courses", "WARNING") as logs:
            with self.assertRaises(CourseClosedError):
                enroll_in_courses(
                    self.student, ["CS202", "CS303"]
                )
        self.assertIn("enroll_closed", logs.output[0])
        self.assertNotIn(self.student.email, logs.output[0])
        self.assertFalse(
            self.student.enrollment_set.exists()
        )
