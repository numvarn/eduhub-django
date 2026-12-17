# ไฟล์ courses/tests/test_views.py
from django.core import mail
from django.urls import reverse
from courses.models import Enrollment
from .base import CourseTestCase

class CourseListTests(CourseTestCase):
    url = reverse("courses:list")

    def test_search_filters_courses(self):
        self.make_course("CS301", title="ปัญญาประดิษฐ์")
        response = self.client.get(self.url, {"q": "ประดิษฐ์"})
        self.assertTemplateUsed(
            response, "courses/course_list.html"
        )
        self.assertContains(response, "CS301")
        self.assertNotContains(response, "CS202")

    def test_htmx_returns_only_partial(self):
        response = self.client.get(
            self.url, headers={"HX-Request": "true"}
        )
        self.assertContains(response, "พบ 1 วิชา")
        self.assertNotContains(response, "<html")
        self.assertIn("HX-Request", response["Vary"])

    def test_query_count_does_not_grow(self):
        with self.assertNumQueries(2):
            self.client.get(self.url)
        for number in range(301, 303):
            self.make_course(f"CS{number}")
        with self.assertNumQueries(2):
            self.client.get(self.url)

class EnrollTests(CourseTestCase):
    def setUp(self):
        self.url = reverse(
            "courses:enroll", args=[self.course.pk]
        )

    def test_login_is_required(self):
        response = self.client.post(self.url)
        login_url = reverse("accounts:login")
        self.assertRedirects(
            response, f"{login_url}?next={self.url}"
        )
        self.assertFalse(Enrollment.objects.exists())

    def test_enroll_sends_one_email(self):
        self.client.force_login(self.student)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.url)
        self.assertRedirects(response, reverse("courses:my"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].to, ["student@example.com"]
        )
        self.assertIn("CS202", mail.outbox[0].subject)

    def test_closed_course_is_rejected(self):
        self.course.is_active = False
        self.course.save()
        self.client.force_login(self.student)
        response = self.client.post(self.url, follow=True)
        self.assertContains(response, "CS202 ไม่เปิดสอน")
        self.assertFalse(Enrollment.objects.exists())
