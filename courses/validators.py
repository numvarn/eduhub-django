# ไฟล์ courses/validators.py
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

MAX_UPLOAD_MB = 5

validate_document = FileExtensionValidator(
    allowed_extensions=["pdf", "docx", "pptx", "zip"],
    message="รองรับเฉพาะไฟล์ %(allowed_extensions)s",
)

def validate_file_size(file) -> None:
    if file.size > MAX_UPLOAD_MB * 1024 * 1024:
        raise ValidationError(
            "ไฟล์ต้องมีขนาดไม่เกิน %(limit)s MB",
            code="file_too_large",
            params={"limit": MAX_UPLOAD_MB},
        )

def validate_pdf_signature(file) -> None:
    """ตรวจว่าไฟล์นามสกุล .pdf มีเนื้อหาเป็น PDF จริง"""
    if file.name.lower().endswith(".pdf"):
        header = file.read(5)
        file.seek(0)
        if header != b"%PDF-":
            raise ValidationError(
                "เนื้อหาไฟล์ไม่ใช่ PDF", code="invalid_pdf"
            )

def validate_zip_signature(file) -> None:
    """ตรวจว่าไฟล์ .docx .pptx และ .zip มีเนื้อหาเป็น ZIP จริง"""
    if file.name.lower().endswith((".docx", ".pptx", ".zip")):
        header = file.read(4)
        file.seek(0)
        if header != b"PK\x03\x04":
            raise ValidationError(
                "เนื้อหาไฟล์ไม่ตรงกับนามสกุล", code="invalid_zip"
            )
