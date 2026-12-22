# ไฟล์ courses/forms.py
import re

from django import forms

from .models import Course, CourseMaterial

class BootstrapFormMixin:
    """กำหนดคลาส CSS ของ Bootstrap 5 ให้วิดเจ็ตทุกตัว"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxSelectMultiple):
                continue
            if isinstance(widget, forms.CheckboxInput):
                css = "form-check-input"
            elif isinstance(widget, forms.Select):
                css = "form-select"
            else:
                css = "form-control"
            widget.attrs["class"] = css

class ContactForm(BootstrapFormMixin, forms.Form):
    TOPICS = {
        "": "- เลือกหัวข้อ -",
        "course": "สอบถามเกี่ยวกับรายวิชา",
        "enroll": "ปัญหาการลงทะเบียน",
        "other": "เรื่องอื่น",
    }

    name = forms.CharField(label="ชื่อผู้ติดต่อ", max_length=100)
    email = forms.EmailField(
        label="อีเมล", help_text="ใช้สำหรับตอบกลับเท่านั้น"
    )
    topic = forms.ChoiceField(label="หัวข้อ", choices=TOPICS)
    message = forms.CharField(
        label="ข้อความ",
        min_length=10,
        widget=forms.Textarea(attrs={"rows": 4}),
        error_messages={
            "min_length": "กรุณาพิมพ์อย่างน้อย 10 ตัวอักษร",
        },
    )

class CourseForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Course
        fields = [
            "code", "title", "category", "tags", "credits",
            "level", "tuition_fee", "cover", "is_active",
        ]
        widgets = {"tags": forms.CheckboxSelectMultiple}
        labels = {"category": "หมวดหมู่", "tags": "ป้ายกำกับ"}
        help_texts = {
            "code": "อักษรอังกฤษ 2 ตัวและตัวเลข 3 ตัว เช่น CS202",
            "tuition_fee": "หน่วยเป็นบาทต่อภาคการศึกษา",
        }

    MAX_FEE_PER_CREDIT = 1000

    def clean_code(self) -> str:
        code = self.cleaned_data["code"].upper()
        if not re.fullmatch(r"[A-Z]{2}[0-9]{3}", code):
            raise forms.ValidationError(
                "รูปแบบรหัสวิชาไม่ถูกต้อง เช่น CS202",
                code="invalid_code",
            )
        return code

    def clean_tuition_fee(self):
        fee = self.cleaned_data["tuition_fee"]
        if fee < 0:
            raise forms.ValidationError(
                "ค่าธรรมเนียมต้องไม่ติดลบ", code="fee_negative"
            )
        return fee

    def clean(self):
        cleaned_data = super().clean()
        credits = cleaned_data.get("credits")
        fee = cleaned_data.get("tuition_fee")
        if cleaned_data.get("is_active"):
            if not cleaned_data.get("category"):
                self.add_error(
                    "category", "รายวิชาที่เปิดสอนต้องระบุหมวดหมู่"
                )
        if credits is not None and fee is not None:
            limit = credits * self.MAX_FEE_PER_CREDIT
            if fee > limit:
                raise forms.ValidationError(
                    "ค่าธรรมเนียมสูงสุดของ %(credits)s หน่วยกิต"
                    "คือ %(limit)s บาท",
                    code="fee_too_high",
                    params={
                        "credits": credits, "limit": limit,
                    },
                )
        return cleaned_data

    def clean_credits(self) -> int:
        credits = self.cleaned_data["credits"]
        if not 1 <= credits <= 6:
            raise forms.ValidationError(
                "หน่วยกิตต้องอยู่ระหว่าง 1 ถึง 6",
                code="invalid_credits",
            )
        return credits

class CourseMaterialForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CourseMaterial
        fields = ["title", "file"]
        help_texts = {
            "file": "PDF, DOCX, PPTX หรือ ZIP ขนาดไม่เกิน 5 MB",
        }
