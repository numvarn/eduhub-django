#!/bin/sh
# ไฟล์ build-vercel.sh (Vercel รันก่อนติดตั้งรุ่นใหม่ทุกครั้ง)
set -e
if [ "$VERCEL_ENV" != "production" ]; then
    echo "skip migrate: not production"
    exit 0
fi
# ไมเกรชันต้องต่อฐานข้อมูลโดยตรง ไม่ผ่านตัวรวมการเชื่อมต่อ
export DATABASE_URL="$DATABASE_URL_UNPOOLED"
python manage.py migrate --noinput
python manage.py setup_roles
if [ "$SEED_DEMO" = "1" ]; then
    python manage.py seed_courses
fi
