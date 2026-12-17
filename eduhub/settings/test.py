# ไฟล์ eduhub/settings/test.py
from .base import *  # noqa: F403

# แฮชรหัสผ่านแบบเร็ว ใช้เฉพาะการทดสอบเท่านั้น
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
TASKS = {
    "default": {
        "BACKEND": "django.tasks.backends.immediate"
                   ".ImmediateBackend",
        "QUEUES": ["default", "emails"],
    },
}
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage"
                   ".InMemoryStorage",
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage"
                   ".StaticFilesStorage",
    },
}
