# ไฟล์ bench_stock.py
# งานทดลองประกอบบทที่ 6: การตัดสต็อกเมื่อรับคำสั่งซื้อพร้อมกัน
# รันจากโฟลเดอร์ที่มีไฟล์ manage.py ของ eduhub
#   python experiments/ch06/bench_stock.py
#   python experiments/ch06/bench_stock.py --output bench_stock.csv
# โปรแกรมสร้างตารางชั่วคราว 3 ตารางที่ขึ้นต้นด้วย exp_stock_
# และลบทิ้งเมื่อจบ ไม่แตะข้อมูลของ eduhub (ต้องใช้ PostgreSQL)
import argparse
import csv
import os
import statistics
import sys
import threading
import time
from collections import Counter

import django

sys.path.insert(0, os.getcwd())  # ให้หาแพ็กเกจ eduhub พบ
# ตั้งแต่บทที่ 13 ไฟล์ settings.py ถูกแยกเป็นโฟลเดอร์
SETTINGS = "eduhub.settings"
if os.path.isdir("eduhub/settings"):
    SETTINGS = "eduhub.settings.dev"
os.environ.setdefault("DJANGO_SETTINGS_MODULE", SETTINGS)
django.setup()

from django.db import (  # noqa: E402
    IntegrityError, connection, connections, models, transaction,
)
from django.db.models import F  # noqa: E402

WORK_SECONDS = 0.01  # แทนเวลาคำนวณค่าส่งและราคาระหว่างอ่านกับเขียน


class Shop(models.Model):
    owner_name = models.CharField(max_length=20)

    class Meta:
        app_label = "exp"
        db_table = "exp_stock_shop"


class Durian(models.Model):
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()

    class Meta:
        app_label = "exp"
        db_table = "exp_stock_durian"


class Order(models.Model):
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE)
    durian = models.ForeignKey(Durian, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    accepted = models.BooleanField(default=False)

    class Meta:
        app_label = "exp"
        db_table = "exp_stock_order"


class OutOfStock(Exception):
    """ทุเรียนเหลือไม่พอสำหรับคำสั่งซื้อนี้"""


def get_order(pk, join_lock):
    """ล็อกคำสั่งซื้อของร้าน โดยเลือกว่าจะล็อกตารางที่ JOIN ด้วยหรือไม่"""
    of = () if join_lock else ("self",)
    orders = Order.objects.select_for_update(of=of)
    return orders.get(pk=pk, shop__owner_name="seller")


@transaction.atomic
def read_then_save(pk, join_lock=False):
    order = get_order(pk, join_lock)
    durian = Durian.objects.get(pk=order.durian_id)
    if durian.quantity < order.quantity:
        raise OutOfStock
    time.sleep(WORK_SECONDS)
    durian.quantity -= order.quantity
    durian.save(update_fields=["quantity"])
    order.accepted = True
    order.save(update_fields=["accepted"])


@transaction.atomic
def f_expression(pk):
    order = get_order(pk, join_lock=False)
    durian = Durian.objects.get(pk=order.durian_id)
    if durian.quantity < order.quantity:
        raise OutOfStock
    time.sleep(WORK_SECONDS)
    Durian.objects.filter(pk=durian.pk).update(
        quantity=F("quantity") - order.quantity
    )
    order.accepted = True
    order.save(update_fields=["accepted"])


@transaction.atomic
def lock_product(pk):
    order = get_order(pk, join_lock=False)
    durian = Durian.objects.select_for_update().get(pk=order.durian_id)
    if durian.quantity < order.quantity:
        raise OutOfStock
    time.sleep(WORK_SECONDS)
    Durian.objects.filter(pk=durian.pk).update(
        quantity=F("quantity") - order.quantity
    )
    order.accepted = True
    order.save(update_fields=["accepted"])


@transaction.atomic
def conditional_update(pk):
    order = get_order(pk, join_lock=False)
    time.sleep(WORK_SECONDS)
    changed = Durian.objects.filter(
        pk=order.durian_id, quantity__gte=order.quantity
    ).update(quantity=F("quantity") - order.quantity)
    if not changed:
        raise OutOfStock
    order.accepted = True
    order.save(update_fields=["accepted"])


def read_then_save_join(pk):
    read_then_save(pk, join_lock=True)


METHODS = {
    "อ่านแล้วบันทึกกลับ": read_then_save,
    "นิพจน์ F": f_expression,
    "ล็อกแถวสินค้า": lock_product,
    "เงื่อนไขใน update": conditional_update,
    "อ่านแล้วบันทึกกลับ + ล็อกผ่าน JOIN": read_then_save_join,
}


def run(method, stock, buyers, same_product):
    """รับคำสั่งซื้อพร้อมกัน แล้วคืนจำนวนผลลัพธ์ สต็อกที่เหลือ และเวลา"""
    for model in (Order, Durian, Shop):
        model.objects.all().delete()
    shop = Shop.objects.create(owner_name="seller")
    count = 1 if same_product else buyers
    durians = [
        Durian.objects.create(shop=shop, quantity=stock)
        for _ in range(count)
    ]
    orders = [
        Order.objects.create(shop=shop, durian=durians[i % count])
        for i in range(buyers)
    ]
    results = []
    ready = threading.Barrier(buyers + 1)

    def worker(pk):
        connection.ensure_connection()
        ready.wait()
        try:
            method(pk)
            results.append("accepted")
        except OutOfStock:
            results.append("refused")
        except IntegrityError:
            results.append("integrity_error")
        finally:
            connections.close_all()

    threads = [
        threading.Thread(target=worker, args=(order.pk,))
        for order in orders
    ]
    for thread in threads:
        thread.start()
    ready.wait()
    start = time.perf_counter()
    for thread in threads:
        thread.join()
    elapsed = (time.perf_counter() - start) * 1000
    left = Durian.objects.order_by("pk").first().quantity
    return Counter(results), left, elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stock", type=int, default=5)
    parser.add_argument("--buyers", type=int, default=20)
    parser.add_argument("--rounds", type=int, default=10)
    parser.add_argument("--output", help="ไฟล์ CSV ที่เก็บผลของทุกรอบ")
    options = parser.parse_args()
    if connection.vendor != "postgresql":
        raise SystemExit("การทดลองนี้ต้องใช้ PostgreSQL")

    tables = [Shop, Durian, Order]
    with connection.schema_editor() as editor:
        for model in tables:
            editor.create_model(model)
    rows = []
    try:
        for case, same in (("สินค้าเดียวกัน", True), ("คนละสินค้า", False)):
            print(f"\n{case}: สต็อก {options.stock} "
                  f"คำสั่งซื้อ {options.buyers} รอบ {options.rounds}")
            for name, method in METHODS.items():
                times, outcomes = [], Counter()
                for number in range(1, options.rounds + 1):
                    result, left, ms = run(
                        method, options.stock, options.buyers, same
                    )
                    times.append(ms)
                    outcomes[(result["accepted"], result["refused"],
                              result["integrity_error"], left)] += 1
                    rows.append([
                        case, name, number, result["accepted"],
                        result["refused"], result["integrity_error"],
                        left, f"{ms:.1f}",
                    ])
                print(f"  {name}: มัธยฐาน {statistics.median(times):.0f} ms")
                for (ok, no, err, left), n in sorted(outcomes.items()):
                    print(f"    รับ {ok} ปฏิเสธ {no} ข้อผิดพลาด {err} "
                          f"เหลือ {left} ({n} รอบ)")
    finally:
        with connection.schema_editor() as editor:
            for model in reversed(tables):
                editor.delete_model(model)
    if options.output:
        with open(options.output, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow([
                "กรณี", "วิธี", "รอบ", "รับ", "ปฏิเสธ",
                "IntegrityError", "สต็อกที่เหลือ", "เวลา (ms)",
            ])
            writer.writerows(rows)


if __name__ == "__main__":
    main()
