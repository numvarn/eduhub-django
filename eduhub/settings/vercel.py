# ไฟล์ eduhub/settings/vercel.py
from .prod import *  # noqa: F403

# ชื่อโดเมนที่ Vercel กำหนดให้แต่ละการติดตั้ง
for name in ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_URL"):
    if host := os.environ.get(name):  # noqa: F405
        ALLOWED_HOSTS.append(host)  # noqa: F405

# ต่อฐานข้อมูลผ่านตัวรวมการเชื่อมต่อ (connection pooler)
DATABASES["default"] |= {  # noqa: F405
    "CONN_MAX_AGE": 0,
    "DISABLE_SERVER_SIDE_CURSORS": True,
}

# ไม่มีตัวทำงานแยก จึงทำงานให้เสร็จภายในคำร้องขอเดียวกัน
TASKS["default"]["BACKEND"] = (  # noqa: F405
    "django.tasks.backends.immediate.ImmediateBackend"
)
