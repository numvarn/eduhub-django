# EduHub

ระบบจัดการรายวิชาที่พัฒนาด้วย Django 6.1 และ PostgreSQL
เป็นโปรเจกต์ประกอบตำรา **การพัฒนาเว็บแอปพลิเคชันด้วย Django**
รายวิชา 4122625 โปรแกรมภาษาคอมพิวเตอร์ชั้นสูง มหาวิทยาลัยราชภัฏศรีสะเกษ
ผู้สอน ผศ.พิศาล สุขขี

โค้ดในคลังนี้เป็นฉบับเมื่อจบบทที่ 14

## สิ่งที่ต้องติดตั้งก่อน

- Python 3.12 ขึ้นไป
- PostgreSQL 15 ขึ้นไป
- Git

## เริ่มใช้งาน

### 1. ดาวน์โหลดโค้ดและติดตั้งแพ็กเกจ

```bash
git clone https://github.com/numvarn/eduhub-django.git
cd eduhub-django
python -m venv .venv
```

เปิดใช้สภาพแวดล้อมเสมือน

- Windows: `.venv\Scripts\activate`
- macOS และ Linux: `source .venv/bin/activate`

```bash
pip install -r requirements-dev.txt
```

### 2. สร้างฐานข้อมูล

เข้าโปรแกรม `psql -U postgres` แล้วรันคำสั่งต่อไปนี้

```sql
CREATE USER eduhub_user WITH PASSWORD 'strong_dev_password' CREATEDB;
CREATE DATABASE eduhub_db OWNER eduhub_user;
```

สิทธิ์ `CREATEDB` จำเป็นสำหรับการรันชุดทดสอบ

### 3. ตั้งค่าตัวแปรสภาพแวดล้อม

คัดลอก `.env.example` เป็น `.env` แล้วแก้ `DB_PASSWORD` ให้ตรงกับข้อ 2

- Windows: `copy .env.example .env`
- macOS และ Linux: `cp .env.example .env`

### 4. สร้างตารางและข้อมูลตัวอย่าง

```bash
python manage.py migrate
python manage.py seed_courses
python manage.py setup_roles
python manage.py createsuperuser
python manage.py runserver
```

เปิด <http://127.0.0.1:8000> ส่วนระบบหลังบ้านอยู่ที่ <http://127.0.0.1:8000/admin/>

บัญชีตัวอย่างต้องตั้งรหัสผ่านก่อนใช้ เช่น `python manage.py changepassword teacher01`

### 5. ทดลองงานเบื้องหลังและอีเมล (บทที่ 11)

เปิดเทอร์มินัลเพิ่มอีก 2 หน้าต่าง และเปิดใช้ `.venv` ทุกหน้าต่าง

```bash
python -m aiosmtpd -n -l 127.0.0.1:1025
python manage.py db_worker --queue-name "*"
```

## รันชุดทดสอบ

```bash
python manage.py test --settings=eduhub.settings.test
```

ต้องผ่านทั้งหมด 27 รายการ

## โครงสร้างโปรเจกต์

| โฟลเดอร์หรือไฟล์ | หน้าที่ |
|---|---|
| `accounts/` | ผู้ใช้ โปรไฟล์ และโทเค็น API |
| `courses/` | รายวิชา การลงทะเบียน API งานเบื้องหลัง และชุดทดสอบ |
| `eduhub/settings/` | การตั้งค่าแยกตามสภาพแวดล้อม |
| `templates/` และ `static/` | เทมเพลตกลางและไฟล์ CSS |
| `Dockerfile`, `compose.yaml`, `nginx.conf` | การรันด้วย Docker (บทที่ 13) |
| `render.yaml` | การติดตั้งบน Render (บทที่ 13) |
| `render-free.yaml` | การสาธิตบน Render ด้วยแผนฟรี ไม่มีตัวทำงาน |
| `experiments/ch06/` | ผลการทดลองเปรียบเทียบวิธีดึงข้อมูล (บทที่ 6) |
| `experiments/ch12/` | การทดสอบภาระของหน้ารายการรายวิชา (บทที่ 12) |
| `eduhub/settings/vercel.py`, `vercel.json`, `build-vercel.sh` | การติดตั้งบน Vercel ร่วมกับ Neon (บทที่ 14) |

## ข้อควรระวัง

ห้ามนำไฟล์ `.env` และ `.env.prod` ขึ้น GitHub
ค่าในไฟล์ตัวอย่างใช้สำหรับการเรียนบนเครื่องของตนเองเท่านั้น

## สัญญาอนุญาต

โค้ดในคลังนี้เผยแพร่ภายใต้สัญญาอนุญาต [MIT](LICENSE)
นำไปใช้ ดัดแปลง และเผยแพร่ต่อได้ โดยต้องคงข้อความลิขสิทธิ์ไว้
สัญญาอนุญาตนี้ครอบคลุมเฉพาะโค้ด ไม่รวมเนื้อหาในตำรา
