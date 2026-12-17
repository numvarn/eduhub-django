# ไฟล์ courses/tests/test_permissions.py
from django.urls import reverse
from .base import CourseTestCase

class PermissionMatrixTests(CourseTestCase):
    """ตรวจสิทธิ์ทุกบทบาทตามตารางที่ 9.4"""

    def test_every_role_on_every_page(self):
        expected = {
            "create": [302, 403, 200, 200, 200],
            "update": [302, 403, 200, 403, 200],
            "material-create": [302, 403, 200, 403, 200],
            "delete": [302, 403, 403, 403, 200],
        }
        users = [None, self.student, self.teacher,
                 self.other_teacher, self.manager]
        for name, codes in expected.items():
            pk = self.course.pk
            args = [] if name == "create" else [pk]
            url = reverse(f"courses:{name}", args=args)
            for user, code in zip(users, codes, strict=True):
                with self.subTest(page=name, user=str(user)):
                    self.client.logout()
                    if user:
                        self.client.force_login(user)
                    response = self.client.get(url)
                    self.assertEqual(
                        response.status_code, code
                    )

    def test_buttons_match_permissions(self):
        url = self.course.get_absolute_url()
        pk = self.course.pk
        edit = reverse("courses:update", args=[pk])
        delete = reverse("courses:delete", args=[pk])
        self.client.force_login(self.teacher)
        response = self.client.get(url)
        self.assertContains(response, f'href="{edit}"')
        self.assertNotContains(response, f'href="{delete}"')
        self.client.force_login(self.student)
        self.assertNotContains(
            self.client.get(url), f'href="{edit}"'
        )

    def test_update_by_other_teacher_changes_nothing(self):
        self.client.force_login(self.other_teacher)
        url = reverse("courses:update", args=[self.course.pk])
        response = self.client.post(url, {"title": "ถูกแก้ไข"})
        self.assertEqual(response.status_code, 403)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "วิชา CS202")
