# ไฟล์ eduhub/settings/prod.py
import os
import dj_database_url
from .base import *  # noqa: F403

ALLOWED_HOSTS = os.environ["ALLOWED_HOSTS"].split(",")
if host := os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(host)

# HTTPS: ปิดได้เฉพาะเมื่อทดลองบนเครื่องของตนเอง
HTTPS_ONLY = os.environ.get("HTTPS_ONLY", "True") == "True"
SECURE_SSL_REDIRECT = HTTPS_ONLY
SESSION_COOKIE_SECURE = HTTPS_ONLY
CSRF_COOKIE_SECURE = HTTPS_ONLY
SECURE_HSTS_SECONDS = 3600 if HTTPS_ONLY else 0
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]

# ฐานข้อมูล
if url := os.environ.get("DATABASE_URL"):
    DATABASES["default"] = dj_database_url.parse(url)
DATABASES["default"] |= {
    "CONN_MAX_AGE": 60, "CONN_HEALTH_CHECKS": True,
}

# ไฟล์สแตติกและไฟล์สื่อ
MIDDLEWARE.insert(
    1, "whitenoise.middleware.WhiteNoiseMiddleware"
)
STORAGES["staticfiles"] = {
    "BACKEND": "whitenoise.storage"
               ".CompressedManifestStaticFilesStorage",
}
if bucket := os.environ.get("S3_BUCKET"):
    S3_ENDPOINT = os.environ["S3_ENDPOINT"]
    STORAGES["default"] = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": bucket,
            "endpoint_url": S3_ENDPOINT,
        },
    }
    SECURE_CSP["img-src"].append(S3_ENDPOINT)

# ส่งบันทึกของ Django รวมถึงข้อผิดพลาด 500 ออกทางเทอร์มินัล
LOGGING["loggers"]["django"] = {
    "handlers": ["console"], "level": "INFO",
    "propagate": False,
}
