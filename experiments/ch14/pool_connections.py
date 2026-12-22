"""เปิดการเชื่อมต่อพร้อมกันจนครบหรือจนล้มเหลว (บทที่ 14)

ตัวอย่าง:
  python pool_connections.py "postgresql://u:p@127.0.0.1:5432/db"
  python pool_connections.py "postgresql://u:p@127.0.0.1:6432/db"
"""
import sys

import psycopg

url, total = sys.argv[1], 150
conns = []
try:
    for _ in range(total):
        conn = psycopg.connect(url, autocommit=True)
        conn.execute("SELECT 1")
        conns.append(conn)
    print("ok", len(conns))
except psycopg.OperationalError as err:
    print(len(conns), type(err).__name__)
    print(str(err).strip().splitlines()[-1])
finally:
    for conn in conns:
        conn.close()
