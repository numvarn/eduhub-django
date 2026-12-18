#!/bin/sh
# ไฟล์ start-free.sh (แผนฟรีของ Render ไม่มี preDeployCommand)
set -e
python manage.py migrate
python manage.py setup_roles
exec gunicorn eduhub.wsgi --access-logfile -
