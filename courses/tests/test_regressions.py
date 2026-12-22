# ไฟล์ courses/tests/test_regressions.py
from accounts.models import ApiToken
from accounts.privacy import export_personal_data
from courses.models import Enrollment
from .base import CourseTestCase

class RegressionTests(CourseTestCase):
    """ป้องกันข้อผิดพลาดที่พบในบทที่ 9 และบทที่ 10"""

    def test_search_ignores_spaces_in_every_channel(self):
        self.make_course("CS301", title="ปัญญาประดิษฐ์")
        q = " ประดิษฐ์ "
        page = self.client.get(
            "/courses/", {"q": q},
            headers={"HX-Request": "true"},
        )
        api = self.client.get("/api/v1/courses", {"q": q})
        self.assertContains(page, "พบ 1 วิชา")
        self.assertEqual(api.json()["count"], 1)

    def test_api_refuses_to_delete_course_with_students(self):
        Enrollment.objects.create(
            course=self.course, student=self.student
        )
        key = ApiToken.issue(self.manager, "ทดสอบ")
        response = self.client.delete(
            "/api/v1/courses/CS202",
            headers={"Authorization": f"Bearer {key}"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertTrue(Enrollment.objects.exists())

    def test_export_covers_table_9_6(self):
        data = export_personal_data(self.teacher)
        for key in ["date_joined", "last_login", "avatar",
                    "enrollments", "teaching"]:
            with self.subTest(key=key):
                self.assertIn(key, data)
        self.assertEqual(data["teaching"], ["CS202"])
