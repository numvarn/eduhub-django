# ไฟล์ rule_matrix.py
# งานทดลองประกอบบทที่ 8: ควรวางกฎตรวจสอบข้อมูลไว้ชั้นใด
# กฎที่ใช้: รายวิชาที่เปิดสอนต้องระบุหมวดหมู่ (กฎเดิมใน CourseForm)
# รันจากโฟลเดอร์ที่มีไฟล์ manage.py ของ eduhub
#   python experiments/ch08/rule_matrix.py
#   python experiments/ch08/rule_matrix.py --output rule_matrix.csv
# ส่วนที่ 1 สร้างตารางชั่วคราวที่ขึ้นต้นด้วย exp_rule_ แล้วลบทิ้งเมื่อจบ
# ส่วนที่ 2 เรียกหน้าเว็บและ API จริงของ eduhub ในทรานแซกชันที่ยกเลิกเสมอ
# (ต้องใช้ PostgreSQL และรัน migrate แล้ว)
import argparse
import csv
import json
import logging
import os
import platform
import sys
from collections import Counter
from uuid import uuid4

import django

sys.path.insert(0, os.getcwd())  # ให้หาแพ็กเกจ eduhub พบ
SETTINGS = "eduhub.settings"
if os.path.isdir("eduhub/settings"):
    SETTINGS = "eduhub.settings.dev"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", SETTINGS)
django.setup()

from django import forms  # noqa: E402
from django.contrib import admin  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.core.exceptions import ValidationError  # noqa: E402
from django.db import (  # noqa: E402
    IntegrityError, connection, models, transaction,
)
from django.db.models import Q  # noqa: E402
from django.test import Client, RequestFactory  # noqa: E402

MESSAGE = "รายวิชาที่เปิดสอนต้องระบุหมวดหมู่"

# ผลลัพธ์ที่เป็นไปได้ของการส่งข้อมูลที่ผิดกฎ 1 ครั้ง
LEAKED = "หลุด"            # ข้อมูลผิดกฎถูกบันทึก
EXPLAINED = "แจ้งเหตุผล"    # ปฏิเสธด้วย ValidationError ที่แสดงแก่ผู้ใช้ได้
DB_ERROR = "ข้อผิดพลาด"     # ปฏิเสธด้วย IntegrityError
SAVED = "บันทึก"            # ข้อมูลถูกกฎและบันทึกสำเร็จ (กลุ่มควบคุม)
BLOCKED = "ไม่บันทึก"       # ไม่บันทึกโดยไม่แจ้งเหตุ ควรตรวจสคริปต์


# ---------- ส่วนที่ 1: วางกฎเดียวกันไว้คนละชั้น ----------

def breaks_rule(course) -> bool:
    return course.is_active and not course.category


def make_model(name, in_model=False, in_db=False):
    """สร้างโมเดลรายวิชาแบบย่อที่วางกฎไว้ตามชั้นที่กำหนด"""
    constraints = []
    if in_db:
        constraints.append(models.CheckConstraint(
            condition=Q(is_active=False) | Q(category__isnull=False),
            name=f"exp_rule_{name}_check",
            violation_error_message=MESSAGE,
        ))

    def clean(self):
        if in_model and breaks_rule(self):
            raise ValidationError(MESSAGE)

    meta = type("Meta", (), {
        "app_label": "exp", "db_table": f"exp_rule_{name}",
        "constraints": constraints, "ordering": ["pk"],
    })
    return type(f"Rule{name.title()}", (models.Model,), {
        "__module__": __name__, "Meta": meta, "clean": clean,
        "title": models.CharField(max_length=50),
        "category": models.CharField(
            max_length=50, null=True, blank=True
        ),
        "is_active": models.BooleanField(default=False),
    })


class Layer:
    """ชั้นที่วางกฎ พร้อมฟอร์มและฟังก์ชันบันทึกของชั้นนั้น"""

    def __init__(self, label, name, in_form=False, in_service=False,
                 **where):
        self.label = label
        self.in_service = in_service
        self.model = make_model(name, **where)

        def clean(form):
            data = super(self.form, form).clean()
            if in_form and data.get("is_active"):
                if not data.get("category"):
                    form.add_error("category", MESSAGE)
            return data

        meta = type("Meta", (), {
            "model": self.model,
            "fields": ["title", "category", "is_active"],
        })
        self.form = type(
            "CourseForm", (forms.ModelForm,),
            {"Meta": meta, "clean": clean},
        )
        # Admin ใช้ฟอร์มที่ Django สร้างให้ เหมือน CourseAdmin ของ eduhub
        self.admin = type("CourseAdmin", (admin.ModelAdmin,), {
            "list_display": ["title", "is_active"],
            "list_editable": ["is_active"],
        })(self.model, admin.AdminSite())

    def write(self, course, **kwargs):
        """จุดบันทึกของวิวและ API ถ้ามีชั้นบริการจะผ่านกฎที่นั่น"""
        if self.in_service and breaks_rule(course):
            raise ValidationError(MESSAGE)
        course.save(**kwargs)


LAYERS = [
    Layer("ไม่มีกฎ", "none"),
    Layer("ฟอร์ม", "form", in_form=True),
    Layer("ชั้นบริการ", "service", in_service=True),
    Layer("โมเดล clean()", "model", in_model=True),
    Layer("ฐานข้อมูล", "db", in_db=True),
    Layer("โมเดล+ฐานข้อมูล", "both", in_model=True, in_db=True),
    Layer("บริการ+โมเดล+ฐานข้อมูล", "all",
          in_service=True, in_model=True, in_db=True),
]


def admin_request(data=None):
    request = RequestFactory().post("/admin/", data or {})
    request.user = get_user_model()(is_superuser=True, is_staff=True)
    return request


def valid_or_raise(form):
    if not form.is_valid():
        raise ValidationError("ฟอร์มไม่ผ่าน")
    return form


def form_data(course):
    return {
        "title": course.title, "category": course.category or "",
        "is_active": "on",
    }


def web_form(layer, course):
    form = valid_or_raise(layer.form(form_data(course), instance=course))
    layer.write(form.save(commit=False))


def admin_form(layer, course):
    request = admin_request()
    form_class = layer.admin.get_form(request, course, change=True)
    form = valid_or_raise(form_class(form_data(course), instance=course))
    obj = layer.admin.save_form(request, form, change=True)
    layer.admin.save_model(request, obj, form, change=True)


def admin_list(layer, course):
    """ติ๊กช่องเปิดสอนในตารางของ Admin ฟอร์มจึงมีเพียง is_active"""
    data = {
        "form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "1",
        "form-0-id": str(course.pk), "form-0-is_active": "on",
    }
    request = admin_request(data)
    formset_class = layer.admin.get_changelist_formset(request)
    formset = formset_class(
        request.POST, queryset=layer.model.objects.filter(pk=course.pk)
    )
    valid_or_raise(formset)
    for form in formset.forms:
        obj = layer.admin.save_form(request, form, change=True)
        layer.admin.save_model(request, obj, form, change=True)


def api_with_form(layer, course):
    """API ที่ส่งข้อมูลเข้าฟอร์มเดียวกับหน้าเว็บ แบบบทที่ 10"""
    web_form(layer, course)


def api_direct(layer, course):
    """API ที่กำหนดค่าแล้วบันทึกเอง"""
    course.is_active = True
    layer.write(course)


def toggle_button(layer, course):
    """ปุ่มสลับสถานะที่บันทึกเฉพาะฟิลด์เดียว"""
    course.is_active = True
    layer.write(course, update_fields=["is_active"])


def queryset_update(layer, course):
    layer.model.objects.filter(pk=course.pk).update(is_active=True)


def bulk_import(layer, course):
    """นำเข้าข้อมูลเป็นชุดด้วย bulk_create()"""
    layer.model.objects.bulk_create([layer.model(
        title=course.title, category=course.category, is_active=True,
    )])


def raw_sql(layer, course):
    table = connection.ops.quote_name(layer.model._meta.db_table)
    with connection.cursor() as cursor:
        cursor.execute(
            f"UPDATE {table} SET is_active = true WHERE id = %s",
            [course.pk],
        )


PATHS = {
    "ฟอร์มหน้าเว็บ": web_form,
    "API ที่ใช้ฟอร์มซ้ำ": api_with_form,
    "API ที่บันทึกเอง": api_direct,
    "ปุ่มสลับสถานะ": toggle_button,
    "Admin หน้าแก้ไข": admin_form,
    "Admin แก้ในตาราง": admin_list,
    "update()": queryset_update,
    "bulk_create()": bulk_import,
    "SQL โดยตรง": raw_sql,
}


def attempt(layer, action, category):
    """เปิดสอนรายวิชา 1 รายการ แล้วตัดสินผลจากแถวในตาราง"""
    rows = layer.model.objects
    rows.all().delete()
    course = rows.create(title="วิชาทดลอง", category=category)
    error = None
    try:
        with transaction.atomic():
            action(layer, course)
    except ValidationError:
        error = EXPLAINED
    except IntegrityError:
        error = DB_ERROR
    if rows.filter(is_active=True).exists():
        return SAVED if category else LEAKED
    return error or BLOCKED


def run_matrix():
    created, rows = [], []
    try:
        for layer in LAYERS:
            with connection.schema_editor() as editor:
                editor.create_model(layer.model)
            created.append(layer.model)
        for path, action in PATHS.items():
            for layer in LAYERS:
                rows.append([
                    "แบบจำลอง", path, layer.label,
                    attempt(layer, action, None),
                    attempt(layer, action, "ซอฟต์แวร์"),
                ])
    finally:
        for model in reversed(created):
            with connection.schema_editor() as editor:
                editor.delete_model(model)
    return rows


# ---------- ส่วนที่ 2: ทางเข้าจริงของ eduhub ----------

class Undo(Exception):
    """ใช้ยกเลิกทรานแซกชันเมื่อทดลองเสร็จ"""


def page_data(response):
    """อ่านค่าตั้งต้นของทุกฟอร์มในหน้า Admin เพื่อส่งกลับทั้งชุด"""
    context = response.context
    if "adminform" in context:
        found = [context["adminform"].form]
        for inline in context["inline_admin_formsets"]:
            found += [inline.formset.management_form, *inline.formset]
    else:
        formset = context["cl"].formset
        found = [formset.management_form, *formset]
    data = {}
    for form in found:
        for bound in form:
            if isinstance(bound.field, forms.FileField):
                continue  # เบราว์เซอร์ไม่ส่งไฟล์เดิมกลับมา
            value = bound.value()
            if value is None or value is False:
                continue
            if isinstance(value, list):
                value = [getattr(item, "pk", item) for item in value]
            data[bound.html_name] = "on" if value is True else value
    return data


def post_admin(client, url, field, query=""):
    data = page_data(client.get(url + query))
    data[field] = "on"
    data["_save"] = "บันทึก"
    return client.post(url + query, data)


def run_eduhub():
    from accounts.models import ApiToken
    from courses.models import Category, Course

    def edit_page(client, course, key):
        return client.post(f"/courses/{course.pk}/edit/", {
            "code": course.code, "title": course.title, "credits": 3,
            "level": "BG", "tuition_fee": 0, "is_active": "on",
            "category": course.category_id or "",
        })

    def toggle(client, course, key):
        return client.post(f"/courses/{course.pk}/toggle/")

    def api_patch(client, course, key):
        return client.patch(
            f"/api/v1/courses/{course.code}",
            json.dumps({"is_active": True}),
            content_type="application/json",
            headers={"Authorization": f"Bearer {key}"},
        )

    def admin_change(client, course, key):
        url = f"/admin/courses/course/{course.pk}/change/"
        return post_admin(client, url, "is_active")

    def admin_changelist(client, course, key):
        return post_admin(
            client, "/admin/courses/course/", "form-0-is_active",
            f"?q={course.code}",
        )

    def update(client, course, key):
        Course.objects.filter(pk=course.pk).update(is_active=True)

    paths = {
        "หน้าแก้ไขรายวิชา": edit_page, "ปุ่มสลับสถานะ": toggle,
        "API PATCH": api_patch, "Admin หน้าแก้ไข": admin_change,
        "Admin แก้ในตาราง": admin_changelist, "update()": update,
    }

    def trial(action, with_category):
        """ทดลอง 1 ครั้งแล้วยกเลิกข้อมูลที่สร้างทั้งหมด"""
        result = None
        try:
            with transaction.atomic():
                mark = uuid4().hex
                user = get_user_model().objects.create_superuser(
                    username=f"exp_{mark[:12]}", password=None
                )
                category = Category.objects.create(
                    name="ทดลอง", slug=f"exp-{mark}"
                )
                # ใช้รหัสที่ถูกรูปแบบและยังไม่มีในฐานข้อมูล
                used = set(Course.objects.values_list("code", flat=True))
                code = next(
                    c for n in range(999, 0, -1)
                    if (c := f"ZZ{n:03}") not in used
                )
                course = Course.objects.create(
                    code=code, title="วิชาทดลอง", is_active=False,
                    category=category if with_category else None,
                )
                course.refresh_from_db()
                key = ApiToken.issue(user, "exp")
                client = Client(headers={"host": "localhost"})
                client.force_login(user)
                try:
                    with transaction.atomic():
                        response = action(client, course, key)
                except IntegrityError:
                    result = DB_ERROR
                else:
                    course.refresh_from_db()
                    status = getattr(response, "status_code", "-")
                    if course.is_active:
                        result = SAVED if with_category else LEAKED
                    elif status in (200, 302, 422):
                        result = EXPLAINED
                    else:
                        result = f"{BLOCKED} ({status})"
                raise Undo
        except Undo:
            return result

    return [
        ["eduhub จริง", path, "ตามโค้ดปัจจุบัน",
         trial(action, False), trial(action, True)]
        for path, action in paths.items()
    ]


# ---------- รายงานผล ----------

def report(rows, real):
    print("ส่วนที่ 1: ผลเมื่อส่งข้อมูลที่ผิดกฎ แยกตามชั้นที่วางกฎ")
    for path in PATHS:
        print(f"\n{path}")
        for _, name, layer, bad, _ in rows:
            if name == path:
                print(f"  {layer}: {bad}")
    print(f"\nสรุปต่อชั้น (จาก {len(PATHS)} ทางเข้า)")
    for layer in LAYERS:
        count = Counter(r[3] for r in rows if r[2] == layer.label)
        print(f"  {layer.label}: " + " ".join(
            f"{name} {count[name]}"
            for name in (LEAKED, EXPLAINED, DB_ERROR)
        ))
    if real:
        print("\nส่วนที่ 2: ทางเข้าจริงของ eduhub")
        for _, path, _, bad, _ in real:
            print(f"  {path}: {bad}")
    everything = rows + real
    odd = [r for r in everything if r[4] != SAVED or BLOCKED in r[3]]
    passed = sum(r[4] == SAVED for r in everything)
    print(f"\nกลุ่มควบคุม: ข้อมูลถูกกฎบันทึกได้ {passed} "
          f"จาก {len(everything)} กรณี")
    for row in odd:
        print("  ต้องตรวจเพิ่ม:", *row)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", help="ไฟล์ CSV ที่เก็บผลทุกกรณี")
    parser.add_argument(
        "--skip-eduhub", action="store_true",
        help="ทำเฉพาะส่วนที่ 1 (ใช้ได้ตั้งแต่ก่อนมี API ในบทที่ 10)",
    )
    options = parser.parse_args()
    if connection.vendor != "postgresql":
        raise SystemExit("การทดลองนี้ต้องใช้ PostgreSQL")
    logging.disable(logging.CRITICAL)
    with connection.cursor() as cursor:
        cursor.execute("SHOW server_version")
        server = cursor.fetchone()[0]
    print(f"Python {platform.python_version()} "
          f"Django {django.get_version()} PostgreSQL {server}\n")

    rows = run_matrix()
    real = [] if options.skip_eduhub else run_eduhub()
    report(rows, real)
    if options.output:
        with open(options.output, "w", newline="",
                  encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow([
                "ชุด", "ทางเข้า", "ชั้นที่วางกฎ",
                "ผลเมื่อข้อมูลผิดกฎ", "ผลเมื่อข้อมูลถูกกฎ",
            ])
            writer.writerows(rows + real)


if __name__ == "__main__":
    main()
