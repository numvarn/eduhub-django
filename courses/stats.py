# ไฟล์ courses/stats.py
from django.core.cache import cache
from django.db.models import Count, Q
from .models import Category

CACHE_KEY = "courses:category-summary"
CACHE_SECONDS = 300

def category_summary() -> list[dict]:
    """จำนวนรายวิชาที่เปิดสอนของแต่ละหมวดหมู่"""
    return cache.get_or_set(
        CACHE_KEY, _query_summary, CACHE_SECONDS
    )

def _query_summary() -> list[dict]:
    active = Q(courses__is_active=True)
    return list(
        Category.objects.annotate(
            total=Count("courses", filter=active)
        ).order_by("slug").values("slug", "total")
    )

def clear_category_summary() -> None:
    cache.delete(CACHE_KEY)
