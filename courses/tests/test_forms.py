# ไฟล์ courses/tests/test_forms.py
from courses.forms import CourseForm
from .base import CourseTestCase

class CourseFormTests(CourseTestCase):
    def make_form(self, **changes) -> CourseForm:
        data = {
            "code": "CS401", "title": "คลาวด์", "credits": 3,
            "level": "BG", "tuition_fee": 1500,
            "category": self.category.pk, "is_active": "on",
        }
        return CourseForm(data | changes)

    def test_code_is_converted_to_uppercase(self):
        form = self.make_form(code="cs401")
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["code"], "CS401")

    def test_rejects_invalid_values(self):
        cases = {
            "code": ["CS40", "C401", "CS4011", "วท401"],
            "credits": [0, 7],
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    form = self.make_form(**{field: value})
                    self.assertIn(field, form.errors)

    def test_active_course_needs_category(self):
        form = self.make_form(category="")
        self.assertFormError(
            form, "category", "รายวิชาที่เปิดสอนต้องระบุหมวดหมู่"
        )

    def test_fee_limit_at_boundary(self):
        self.assertTrue(
            self.make_form(tuition_fee=3000).is_valid()
        )
        form = self.make_form(tuition_fee=3001)
        self.assertTrue(
            form.has_error("__all__", code="fee_too_high")
        )
