# ไฟล์ courses/tests/test_validators.py
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.test import SimpleTestCase
from courses.validators import (
    MAX_UPLOAD_MB, validate_file_size, validate_pdf_signature,
)

class FileValidatorTests(SimpleTestCase):
    def test_accepts_real_pdf(self):
        file = ContentFile(b"%PDF-1.7 demo", name="a.pdf")
        validate_pdf_signature(file)
        self.assertEqual(file.read(5), b"%PDF-")

    def test_rejects_fake_pdf(self):
        file = ContentFile(b"<script>", name="a.pdf")
        with self.assertRaises(ValidationError) as caught:
            validate_pdf_signature(file)
        self.assertEqual(caught.exception.code, "invalid_pdf")

    def test_rejects_large_file(self):
        size = MAX_UPLOAD_MB * 1024 * 1024 + 1
        file = ContentFile(b"0" * size, name="big.zip")
        with self.assertRaises(ValidationError):
            validate_file_size(file)
