# ไฟล์ courses/management/commands/bench_fetch.py
# งานทดลองประกอบบทที่ 6: เปรียบเทียบวิธีอ่าน ForeignKey 4 วิธี
# python manage.py bench_fetch --sizes 100 1000 10000 --repeat 30
import csv
import platform
import statistics
import time
import tracemalloc

import django
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection, models, transaction
from django.test.utils import CaptureQueriesContext

from courses.models import Category, Course

METHODS = {
    "ปกติ (FETCH_ONE)": lambda q: q,
    "select_related": lambda q: q.select_related("category"),
    "prefetch_related": lambda q: q.prefetch_related("category"),
    "FETCH_PEERS": lambda q: q.fetch_mode(models.FETCH_PEERS),
}


def read_all(queryset) -> None:
    for course in queryset:
        course.category.name


class Command(BaseCommand):
    help = "วัดจำนวนคำสั่ง SQL เวลา และหน่วยความจำของวิธีดึงข้อมูล"

    def add_arguments(self, parser):
        parser.add_argument(
            "--sizes", nargs="+", type=int, default=[100, 1000, 10000]
        )
        parser.add_argument("--repeat", type=int, default=30)
        parser.add_argument("--categories", type=int, default=50)
        parser.add_argument("--output", default="bench_fetch.csv")

    def handle(self, *args, **options):
        settings.DEBUG = False  # ไม่ให้การเก็บบันทึก SQL รบกวนเวลา
        with connection.cursor() as cursor:
            cursor.execute("SHOW server_version")
            server = cursor.fetchone()[0]
        self.stdout.write(
            f"Python {platform.python_version()} "
            f"Django {django.get_version()} PostgreSQL {server} "
            f"{platform.platform()}"
        )
        results = []
        for size in options["sizes"]:
            # ข้อมูลทดลองอยู่ในทรานแซกชันและถูกยกเลิกทั้งหมดเมื่อจบ
            with transaction.atomic():
                self.create_rows(size, options["categories"])
                for name, build in METHODS.items():
                    row = self.measure(name, build, size, options["repeat"])
                    results.append(row)
                    self.stdout.write(
                        f"{size:>6} {name:<18} {row['queries']:>6} คำสั่ง "
                        f"มัธยฐาน {row['median_ms']:>9.2f} ms "
                        f"IQR {row['iqr_ms']:>7.2f} "
                        f"หน่วยความจำ {row['peak_kb']:>7.0f} KB"
                    )
                transaction.set_rollback(True)
        with open(options["output"], "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=results[0])
            writer.writeheader()
            writer.writerows(results)
        self.stdout.write(f"บันทึกผลที่ {options['output']}")

    def create_rows(self, size: int, categories: int) -> None:
        cats = Category.objects.bulk_create(
            Category(name=f"หมวดทดลอง {n}", slug=f"bench-{n}")
            for n in range(categories)
        )
        Course.objects.bulk_create(
            Course(code=f"B{n:06}", title=f"วิชาทดลอง {n}",
                   category=cats[n % categories])
            for n in range(size)
        )
        with connection.cursor() as cursor:
            cursor.execute("ANALYZE courses_course")
            cursor.execute("ANALYZE courses_category")

    def measure(self, name, build, size: int, repeat: int) -> dict:
        def queryset():
            return build(Course.objects.filter(code__startswith="B"))

        with CaptureQueriesContext(connection) as queries:
            read_all(queryset())  # นับคำสั่งและอุ่นเครื่องไปพร้อมกัน
            count = len(queries)
        times = []
        for _ in range(repeat):
            start = time.perf_counter()
            read_all(queryset())
            times.append((time.perf_counter() - start) * 1000)
        tracemalloc.start()
        read_all(queryset())
        peak = tracemalloc.get_traced_memory()[1] / 1024
        tracemalloc.stop()
        q1, median, q3 = statistics.quantiles(times, n=4)
        return {
            "rows": size, "method": name, "queries": count,
            "median_ms": round(median, 3), "iqr_ms": round(q3 - q1, 3),
            "peak_kb": round(peak, 1), "repeat": repeat,
        }
