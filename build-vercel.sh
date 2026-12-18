#!/bin/sh
# ไฟล์ build-vercel.sh (Vercel รันก่อนติดตั้งรุ่นใหม่ทุกครั้ง)
set -e
# ไมเกรชันต้องต่อฐานข้อมูลโดยตรง ไม่ผ่าน pooler
export DATABASE_URL="$DATABASE_URL_UNPOOLED"
python manage.py migrate --noinput
python manage.py setup_roles
python manage.py seed_courses
