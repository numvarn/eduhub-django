# ตัวอย่างเสริมบทที่ 10: Webhook สำหรับแชตบอต (หัวข้อ 10.2.3)

ตัวอย่างนี้เขียนขึ้นใหม่เพื่อการสอน ไม่ใช่ซอร์สโค้ดของแชตบอตน้องลำดวน
และไม่ได้รวมอยู่ในโค้ดหลักของ `eduhub` บทอื่นจึงไม่ต้องใช้

## วิธีติดตั้ง

รันจากโฟลเดอร์ที่มีไฟล์ `manage.py`

```bash
patch -p1 < experiments/ch10/webhook.patch
cp experiments/ch10/webhook.py courses/webhook.py
cp experiments/ch10/webhook_tests.py courses/tests/test_webhook.py
python manage.py test --settings=eduhub.settings.test
```

`shell_demo.py` คือคำสั่งที่ใช้ใน Django Shell ต้องรัน `seed_courses` ก่อน

## สิ่งที่ทดสอบแล้ว

ทดสอบเมื่อ 19 ธันวาคม 2569 บน Linux, Python 3.13, Django 6.1.4, Django Ninja 1.8.0
และ PostgreSQL 16 ชุดทดสอบผ่าน 33 รายการ (เดิม 27 รายการ และใหม่ 6 รายการ)
โค้ดหลักรุ่นปัจจุบันมีชุดทดสอบ 30 รายการ เมื่อติดตั้งตัวอย่างนี้แล้วจึงเป็น 36 รายการ
ใช้ข้อมูลจำลองเท่านั้น ยังไม่ได้เชื่อมต่อกับ Dialogflow หรือ LINE จริง
