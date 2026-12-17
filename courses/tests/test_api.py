# ไฟล์ courses/tests/test_api.py
from accounts.models import ApiToken
from courses.models import Course
from .base import CourseTestCase

class CourseApiTests(CourseTestCase):
    url = "/api/v1/courses"

    def call(self, method, path="", user=None, data=None):
        headers = {}
        if user:
            key = ApiToken.issue(user, "ทดสอบ")
            headers["Authorization"] = f"Bearer {key}"
        return getattr(self.client, method)(
            self.url + path, data, headers=headers,
            content_type="application/json",
        )

    def test_create_needs_token_and_permission(self):
        data = {"code": "CS401", "title": "คลาวด์"}
        cases = [(None, 401), (self.student, 403),
                 (self.teacher, 201)]
        for user, code in cases:
            with self.subTest(user=str(user)):
                response = self.call("post", "", user, data)
                self.assertEqual(response.status_code, code)
        course = Course.objects.get(code="CS401")
        self.assertEqual(course.instructor, self.teacher)

    def test_patch_uses_form_rules(self):
        response = self.call(
            "patch", "/CS202", self.teacher, {"credits": 9}
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn("credits", response.json()["errors"])

    def test_code_is_case_insensitive(self):
        response = self.call("get", "/cs202")
        self.assertEqual(response.status_code, 200)
