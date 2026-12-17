# ไฟล์ eduhub/settings/dev.py
from .base import *  # noqa: F403

DEBUG = True
SHOW_TOOLBAR = True
INSTALLED_APPS += ["debug_toolbar"]  # noqa: F405
MIDDLEWARE.insert(  # noqa: F405
    0, "debug_toolbar.middleware.DebugToolbarMiddleware"
)
INTERNAL_IPS = ["127.0.0.1"]
