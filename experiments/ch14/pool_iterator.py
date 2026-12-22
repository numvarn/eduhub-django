"""เรียก iterator() พร้อมกันหลายเธรดผ่านตัวรวมการเชื่อมต่อ (บทที่ 14)

รันจากโฟลเดอร์รากของโปรเจกต์ โดยกำหนด DATABASE_URL เป็นที่อยู่ผ่านตัวรวม
  python experiments/ch14/pool_iterator.py 0   # ค่าเริ่มต้นของ Django
  python experiments/ch14/pool_iterator.py 1   # ปิดเคอร์เซอร์ฝั่งเซิร์ฟเวอร์
"""
import os
import sys
import threading

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "eduhub.settings.prod")

import django  # noqa: E402

django.setup()

from django.conf import settings  # noqa: E402
from django.db import connection  # noqa: E402

from courses.models import Course  # noqa: E402

settings.DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = (
    sys.argv[1] == "1"
)
threads, rounds = 10, 20
ok, errors = [0], []
lock = threading.Lock()


def work():
    for _ in range(rounds):
        try:
            for _course in Course.objects.iterator():
                pass
            with lock:
                ok[0] += 1
        except Exception as err:
            with lock:
                errors.append(str(err).splitlines()[0])
        finally:
            connection.close()


pool = [threading.Thread(target=work) for _ in range(threads)]
for t in pool:
    t.start()
for t in pool:
    t.join()
print("ok", ok[0], "failed", len(errors))
if errors:
    print(errors[0])
