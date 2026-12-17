# ไฟล์ courses/schemas.py
from decimal import Decimal
from ninja import Field, Schema

class CategoryOut(Schema):
    name: str
    slug: str

class CourseOut(Schema):
    code: str
    title: str
    credits: int
    level: str
    tuition_fee: Decimal
    is_active: bool
    category: CategoryOut | None
    tags: list[str]

    @staticmethod
    def resolve_tags(course) -> list[str]:
        return [tag.name for tag in course.tags.all()]

class CourseIn(Schema):
    code: str = Field(max_length=10, examples=["CS401"])
    title: str = Field(max_length=150)
    credits: int = Field(3, ge=1, le=6)
    level: str = "BG"
    tuition_fee: Decimal = Field(Decimal(0), ge=0)
    is_active: bool = False
    category: int | None = None
    tags: list[int] = []
