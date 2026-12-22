"""แยกปัจจัยที่อาจทำให้ผลทดสอบภาระหัวข้อ 12.4 สองวันต่างกัน

รันจากโฟลเดอร์ที่มี manage.py และวางไฟล์นี้ไว้ข้าง bench_load.py
  python bench_factors.py --output factors.csv

ปัจจัย: รุ่น PostgreSQL วิธีเชื่อมต่อ ลำดับภาระ และโพรเซสอื่นที่ใช้ซีพียู
ฐานข้อมูลต้อง migrate และ seed_courses ไว้แล้ว โปรแกรมอ่านอย่างเดียว
"""
import argparse
import csv
import itertools
import os
import random
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench_load as base  # noqa: E402

# รุ่น: (พอร์ต, โฟลเดอร์ของ Unix socket) กำหนดผ่านตัวแปรสภาพแวดล้อม
SERVERS = {
    "16": (os.environ.get("PG16_PORT", "5516"), os.environ.get("PG16_SOCK")),
    "18": (os.environ.get("PG18_PORT", "5518"), os.environ.get("PG18_SOCK")),
}
STEPS = {"full": [1, 5, 10, 20, 50], "short": [5, 50]}


def cpu_seconds(pid):
    """เวลา CPU รวมของ Gunicorn ทุกโพรเซส"""
    tree = [psutil.Process(pid)]
    tree += tree[0].children(recursive=True)
    return sum(sum(p.cpu_times()[:2]) for p in tree)


def one(pool, folder, row, requests):
    port, sock = SERVERS[row["pg"]]
    os.environ["DB_PORT"] = port
    os.environ["DB_HOST"] = sock if row["conn"] == "socket" else base.HOST
    busy = [subprocess.Popen([sys.executable, "-c", "while True: pass"])
            for _ in range(row["busy"])]
    server, web = base.start_server(
        row["workers"], os.environ["DB_NAME"], folder)
    out = []
    try:
        base.measure(pool, web, 50, 200)
        for users in STEPS[row["steps"]]:
            time.sleep(1)
            cpu = cpu_seconds(server.pid)
            r = base.measure(pool, web, users, requests)
            cpu = cpu_seconds(server.pid) - cpu
            out.append(row | {
                "users": users, "median_ms": round(r["median"], 2),
                "p95_ms": round(r["p95"], 2), "rate": round(r["rate"], 1),
                "failed": r["failed"],
                "cpu_ms_per_req": round(cpu * 1000 / r["requests"], 3),
                "cores_used": round(cpu / r["wall_s"], 2),
            })
    finally:
        base.stop_server(server)
        for p in busy:
            p.kill()
            p.wait()
    return out


def done(path):
    if not Path(path).exists():
        return set()
    with open(path) as f:
        return {tuple(r[k] for k in KEYS) for r in csv.DictReader(f)}


KEYS = ["round", "workers", "pg", "conn", "steps", "busy"]


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--rounds", type=int, default=5)
    a.add_argument("--workers", type=int, nargs="+", default=[1])
    a.add_argument("--pg", nargs="+", default=["16", "18"])
    a.add_argument("--conn", nargs="+", default=["tcp", "socket"])
    a.add_argument("--steps", nargs="+", default=["full", "short"])
    a.add_argument("--busy", type=int, nargs="+", default=[0, 4, 8])
    a.add_argument("--requests", type=int, default=600)
    a.add_argument("--output", default="factors.csv")
    o = a.parse_args()
    with tempfile.TemporaryDirectory() as folder, ProcessPoolExecutor(
            base.CLIENT_PROCESSES, mp_context=get_context("spawn")) as pool:
        Path(folder, "bench_load_settings.py").write_text(
            base.SETTINGS, encoding="utf-8")
        for number in range(1, o.rounds + 1):
            plan = list(itertools.product(
                o.workers, o.pg, o.conn, o.steps, o.busy))
            random.Random(number).shuffle(plan)     # สุ่มลำดับใหม่ทุกรอบ
            for values in plan:
                row = dict(zip(KEYS, (number, *values)))
                if tuple(map(str, row.values())) in done(o.output):
                    continue
                rows = one(pool, folder, row, o.requests)
                new = not Path(o.output).exists()
                with open(o.output, "a", newline="") as f:
                    w = csv.DictWriter(f, rows[0].keys())
                    if new:
                        w.writeheader()
                    w.writerows(rows)
                print(rows[-1], flush=True)
    print("ครบแล้ว")


if __name__ == "__main__":
    main()
