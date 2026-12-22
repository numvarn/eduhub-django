# ไฟล์ bench_load.py
# งานทดลองประกอบบทที่ 12: การทดสอบภาระของหน้ารายการรายวิชา
# รันจากโฟลเดอร์ที่มีไฟล์ manage.py ของ eduhub (macOS หรือ Linux)
#   python experiments/ch12/bench_load.py
#   python experiments/ch12/bench_load.py --output bench_load.csv
# โปรแกรมสร้างฐานข้อมูลทดสอบแยก เปิด Gunicorn ในเครื่อง แล้วลบทิ้งเมื่อจบ
# เรียกได้เฉพาะ 127.0.0.1 จึงส่งภาระไปยังเว็บไซต์ภายนอกไม่ได้
import argparse
import csv
import http.client
import os
import platform
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

HOST = "127.0.0.1"
PAGE = "/courses/"
TIMEOUT = 10  # วินาที นานกว่านี้นับว่าล้มเหลว
CLIENT_PROCESSES = 4  # แบ่งผู้ใช้จำลองไปหลายโพรเซส
# ใช้การตั้งค่าของระบบจริง ยกเว้นส่วนที่ต้องเตรียมไฟล์ล่วงหน้า
SETTINGS = '''
from eduhub.settings.prod import *
STORAGES["staticfiles"] = {
    "BACKEND": "django.contrib.staticfiles.storage"
               ".StaticFilesStorage",
}
LOGGING["loggers"]["django"]["level"] = "ERROR"
'''


def simulate_users(port: int, users: int, per_user: int) -> list[tuple]:
    """ผู้ใช้แต่ละคนเปิดหน้าเดิมซ้ำทันทีที่ได้คำตอบ"""
    results: list[tuple] = []
    start = threading.Barrier(users)

    def one_user() -> None:
        start.wait()
        for _ in range(per_user):
            began = time.perf_counter()
            ok = False
            try:
                conn = http.client.HTTPConnection(
                    HOST, port, timeout=TIMEOUT
                )
                conn.request("GET", PAGE)
                response = conn.getresponse()
                body = response.read()
                ok = response.status == 200 and len(body) > 0
                conn.close()
            except (OSError, http.client.HTTPException):
                pass
            ended = time.perf_counter()
            results.append((began, ended, ok))

    threads = [threading.Thread(target=one_user) for _ in range(users)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


def split(users: int) -> list[int]:
    """แบ่งผู้ใช้ให้แต่ละโพรเซสเท่า ๆ กัน เช่น 10 คนเป็น 3, 3, 2, 2"""
    count = min(users, CLIENT_PROCESSES)
    return [users // count + (i < users % count) for i in range(count)]


def measure(pool, port: int, users: int, requests: int) -> dict:
    per_user = max(1, requests // users)
    jobs = [
        pool.submit(simulate_users, port, n, per_user) for n in split(users)
    ]
    rows = [row for job in jobs for row in job.result()]
    return summarize(rows)


def summarize(rows: list[tuple]) -> dict:
    """ใช้ช่วงการวัดเดียวกันทุกค่า นับเฉพาะคำขอสำเร็จใน W, λ และ L"""
    times = sorted((end - began) * 1000 for began, end, ok in rows if ok)
    wall = max(r[1] for r in rows) - min(r[0] for r in rows)
    failed = sum(not ok for *_, ok in rows)
    if not times:
        raise SystemExit("ทุกคำร้องขอล้มเหลว ตรวจข้อความของ Gunicorn")
    if wall <= 0:
        raise ValueError("ช่วงวัดต้องยาวกว่าศูนย์")
    # พื้นที่ใต้กราฟจำนวนคำขอสำเร็จที่กำลังดำเนินการ หารด้วยช่วงวัด
    elapsed_ms = sum(times)
    return {
        "median": statistics.median(times),
        "p95": times[max(0, -(-len(times) * 95 // 100) - 1)],
        "rate": len(times) / wall,
        "failed": failed * 100 / len(rows),
        "requests": len(rows),
        "successes": len(times),
        "wall_s": wall,
        "mean_ms": elapsed_ms / len(times),
        "mean_inflight": elapsed_ms / (1000 * wall),
    }


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        return sock.getsockname()[1]


def start_server(workers: int, db_name: str, folder: str):
    port = free_port()
    env = os.environ | {
        "DJANGO_SETTINGS_MODULE": "bench_load_settings",
        "PYTHONPATH": os.pathsep.join([folder, os.getcwd()]),
        "ALLOWED_HOSTS": HOST,
        "HTTPS_ONLY": "False",
        "DB_NAME": db_name,
        # ไม่ให้ค่าของระบบจริงในเครื่องทับฐานข้อมูลทดสอบ
        "DATABASE_URL": "",
        "S3_BUCKET": "",
        "OBJC_DISABLE_INITIALIZE_FORK_SAFETY": "YES",  # สำหรับ macOS
        "PYTHONWARNINGS": "ignore::UserWarning",  # ไม่มี staticfiles/
    }
    env.pop("WEB_CONCURRENCY", None)
    env.pop("GUNICORN_CMD_ARGS", None)
    server = subprocess.Popen(
        [sys.executable, "-m", "gunicorn", "eduhub.wsgi",
         "--bind", f"{HOST}:{port}", "--workers", str(workers),
         "--log-level", "error"],
        env=env,
    )
    for _ in range(100):
        if server.poll() is not None:
            raise SystemExit("เปิด Gunicorn ไม่สำเร็จ")
        try:
            conn = http.client.HTTPConnection(HOST, port, timeout=TIMEOUT)
            conn.request("GET", PAGE)
            status = conn.getresponse().status
            conn.close()
            if status == 200:
                return server, port
            stop_server(server)
            raise SystemExit(f"หน้ารายการรายวิชาตอบรหัส {status}")
        except OSError:
            time.sleep(0.1)
    stop_server(server)
    raise SystemExit("Gunicorn ไม่พร้อมภายใน 10 วินาที")


def stop_server(server) -> None:
    server.terminate()
    try:
        server.wait(timeout=10)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", nargs="+", type=int, default=[1, 2, 4])
    parser.add_argument(
        "--users", nargs="+", type=int, default=[1, 5, 10, 20, 50]
    )
    parser.add_argument("--requests", type=int, default=600)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--output", help="ไฟล์ CSV ที่เก็บผลของทุกรอบ")
    options = parser.parse_args()

    sys.path.insert(0, os.getcwd())  # ให้หาแพ็กเกจ eduhub พบ
    os.environ["DJANGO_SETTINGS_MODULE"] = "eduhub.settings.test"
    import django
    django.setup()
    from django.core.management import call_command
    from django.db import connection

    print(
        f"{platform.platform()} {os.cpu_count()} คอร์ "
        f"Python {platform.python_version()} Django {django.__version__}"
    )
    original = connection.settings_dict["NAME"]
    db_name = connection.creation.create_test_db(
        verbosity=0, autoclobber=True, serialize=False
    )
    rows = []
    try:
        with connection.cursor() as cursor:
            cursor.execute("SHOW server_version")
            print("PostgreSQL", cursor.fetchone()[0])
        call_command("seed_courses")
        connection.close()
        with (
            tempfile.TemporaryDirectory() as folder,
            ProcessPoolExecutor(
                CLIENT_PROCESSES, mp_context=get_context("spawn")
            ) as pool,
        ):
            Path(folder, "bench_load_settings.py").write_text(
                SETTINGS, encoding="utf-8"
            )
            for workers in options.workers:
                rows += run_server(pool, workers, db_name, folder, options)
    finally:
        connection.creation.destroy_test_db(original, verbosity=0)
    if options.output:
        save(options.output, rows)


def run_server(pool, workers, db_name, folder, options) -> list[list]:
    rows = []
    server, port = start_server(workers, db_name, folder)
    try:
        measure(pool, port, max(options.users), 200)  # อุ่นเครื่อง ไม่นับผล
        for number in range(1, options.rounds + 1):
            for users in options.users:
                time.sleep(2)  # ให้ระบบปฏิบัติการคืนพอร์ต
                result = measure(pool, port, users, options.requests)
                rows.append([workers, users, number, *result.values()])
    finally:
        stop_server(server)

    print(f"\nGunicorn {workers} โพรเซส (มัธยฐานของ {options.rounds} รอบ)")
    print("ผู้ใช้  มัธยฐาน ms  P95 ms  คำร้องขอ/วินาที  ล้มเหลว %")
    for users in options.users:
        group = [row[3:] for row in rows if row[1] == users]
        median, p95, rate, failed, _ = map(statistics.median, zip(*(r[:5] for r in group)))
        print(
            f"{users:5d}  {median:10.1f}  {p95:6.1f}"
            f"  {rate:15.1f}  {failed:9.1f}"
        )
    return rows


def save(path: str, rows: list[list]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow([
            "โพรเซส", "ผู้ใช้", "รอบ", "มัธยฐาน (ms)", "P95 (ms)",
            "คำร้องขอต่อวินาที", "ล้มเหลว (%)", "จำนวนคำร้องขอ",
            "สำเร็จ", "ช่วงวัด (s)", "เฉลี่ย W (ms)", "เฉลี่ย L (คำร้องขอ)",
        ])
        for row in rows:
            writer.writerow(
                row
            )
    print("\nบันทึกผลที่", path)


if __name__ == "__main__":
    main()
