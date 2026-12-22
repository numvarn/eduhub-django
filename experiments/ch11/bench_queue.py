"""เปรียบเทียบคิวบน PostgreSQL (django-tasks-db) กับ Celery ที่ใช้ Redis

  python bench_queue.py drain    วัดอัตราทำงานสูงสุดเมื่อมีงานรออยู่แล้ว
  python bench_queue.py impact   วัดเวลาของธุรกรรมหลักเมื่อคิวทำงานพร้อมกัน

ใช้ฐานข้อมูลเฉพาะการทดลอง (BENCH_DB) เพราะโปรแกรมล้างตารางคิวทุกรอบ
"""
import argparse
import csv
import glob
import multiprocessing as mp
import os
import random
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bench_settings")
os.environ.setdefault("BENCH_LOG", tempfile.mkdtemp() + "/log")
import django  # noqa: E402

django.setup()
from django.conf import settings  # noqa: E402
from django.db import connection  # noqa: E402
import psycopg  # noqa: E402
import redis  # noqa: E402
import bench_tasks as jobs  # noqa: E402

D = settings.DATABASES["default"]
DSN = dict(dbname=D["NAME"], user=D["USER"], password=D["PASSWORD"],
           host=D["HOST"], port=D["PORT"])
TABLE = "django_tasks_database_dbtaskresult"
COURSES = 200


def pct(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * p))]


def reset(history=0):
    """ล้างคิว ตารางจำลอง และไฟล์เวลา แล้วเติมประวัติงานเก่าตามจำนวน"""
    for name in glob.glob(os.environ["BENCH_LOG"] + ".*"):
        os.unlink(name)
    redis.Redis.from_url(jobs.app.conf.broker_url).flushdb()
    with connection.cursor() as c:
        c.execute(f"TRUNCATE {TABLE}")
        c.execute("DROP TABLE IF EXISTS bench_seat, bench_enroll")
        c.execute("CREATE TABLE bench_seat (id int primary key, used int)")
        c.execute("INSERT INTO bench_seat SELECT g, 0 "
                  "FROM generate_series(1, %s) g", [COURSES])
        c.execute("CREATE TABLE bench_enroll (id bigserial primary key, "
                  "course_id int REFERENCES bench_seat, at timestamptz)")
        if history:
            jobs.db_job.enqueue(0.0)
            c.execute("SELECT string_agg(quote_ident(column_name), ',') FROM "
                      "information_schema.columns WHERE table_name = %s "
                      "AND column_name NOT IN ('id', 'status')", [TABLE])
            cols = c.fetchone()[0]
            c.execute(f"INSERT INTO {TABLE} (id, status, {cols}) SELECT "
                      f"gen_random_uuid(), 'SUCCESSFUL', {cols} "
                      f"FROM {TABLE}, generate_series(1, %s)", [history])
            c.execute(f"DELETE FROM {TABLE} WHERE status = 'READY'")
        c.execute(f"VACUUM ANALYZE {TABLE}")
        c.execute("CHECKPOINT")


def start_workers(kind, count, interval=1):
    """เริ่มตัวทำงาน แล้วรอจนพร้อมรับงาน"""
    out = dict(cwd=HERE, stdout=subprocess.DEVNULL,
               stderr=subprocess.DEVNULL)
    if kind == "db":
        procs = [subprocess.Popen(
            [sys.executable, "-m", "django", "db_worker",
             "--no-startup-delay", "--interval", str(interval)],
            **out) for _ in range(count)]
        time.sleep(3)
    else:
        procs = [subprocess.Popen(
            [sys.executable, "-m", "celery", "-A", "bench_tasks", "worker",
             "-c", str(count), "--without-gossip", "--without-mingle",
             "-l", "ERROR"], **out)]
        while not jobs.app.control.ping(timeout=0.5):
            pass
    return procs


def stop(procs):
    for p in procs:
        p.send_signal(signal.SIGTERM)
    for p in procs:
        try:
            p.wait(15)
        except subprocess.TimeoutExpired:
            p.kill()


def send(kind):
    if kind == "db":
        jobs.db_job.enqueue(time.time())
    else:
        jobs.redis_job.delay(time.time())


def read_log():
    rows = []
    for name in glob.glob(os.environ["BENCH_LOG"] + ".*"):
        with open(name) as f:
            rows += [tuple(map(float, r.split())) for r in f]
    return rows


def drain(kind, workers, count, history):
    """ให้ตัวทำงานพร้อมก่อน พักไว้ แล้วใส่งานทั้งหมด จึงให้เริ่มพร้อมกัน"""
    reset(history)
    procs = start_workers(kind, workers)
    group = [k for p in procs for k in family(p.pid)]
    for pid in group:
        os.kill(pid, signal.SIGSTOP)
    begin = time.perf_counter()
    for _ in range(count):
        send(kind)
    put = count / (time.perf_counter() - begin)
    for pid in reversed(group):
        os.kill(pid, signal.SIGCONT)
    limit = time.time() + 120
    while len(read_log()) < count and time.time() < limit:
        time.sleep(0.2)
    stop(procs)
    done = sorted(r[1] for r in read_log())
    assert len(done) == count, (kind, workers, len(done))
    return put, (count - 1) / (done[-1] - done[0])


def family(pid):
    import psutil
    p = psutil.Process(pid)
    return [pid] + [c.pid for c in p.children(recursive=True)]


def client(seconds, think, seed, out):
    """ธุรกรรมหลัก: ล็อกที่นั่งของรายวิชา เพิ่มการลงทะเบียน แล้วปรับยอด"""
    rnd = random.Random(seed)
    times = []
    with psycopg.connect(**DSN) as conn:
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            course = rnd.randint(1, COURSES)
            t = time.perf_counter()
            with conn.transaction():
                conn.execute("SELECT used FROM bench_seat WHERE id = %s "
                             "FOR UPDATE", [course])
                conn.execute("INSERT INTO bench_enroll (course_id, at) "
                             "VALUES (%s, now())", [course])
                conn.execute("UPDATE bench_seat SET used = used + 1 "
                             "WHERE id = %s", [course])
            times.append((time.perf_counter() - t) * 1000)
            time.sleep(think * rnd.uniform(0.5, 1.5))
    out.put(times)


def producer(kind, rate, seconds, out):
    """ส่งงานตามอัตราที่กำหนด ไม่ขึ้นกับว่าตัวทำงานทันหรือไม่"""
    connection.close()
    begin = time.perf_counter()
    n = 0
    while (now := time.perf_counter() - begin) < seconds:
        if n < now * rate:
            send(kind)
            n += 1
        else:
            time.sleep(min(0.002, 1 / rate))
    out.put(n)


def impact(kind, rate, workers, seconds, clients, think, interval):
    reset()
    connection.close()
    procs = start_workers(kind, workers, interval) if rate else []
    q, sent = mp.Queue(), mp.Queue()
    with psycopg.connect(**DSN, autocommit=True) as conn:
        wal = "SELECT pg_current_wal_lsn() - '0/0'::pg_lsn"
        before = conn.execute(wal).fetchone()[0]
        ps = [mp.Process(target=client, args=(seconds, think, i, q))
              for i in range(clients)]
        if rate:
            ps.append(mp.Process(target=producer,
                                 args=(kind, rate, seconds, sent)))
        for p in ps:
            p.start()
        times = [t for _ in range(clients) for t in q.get()]
        n = sent.get() if rate else 0
        ended = time.time()
        for p in ps:
            p.join()
        used = conn.execute(wal).fetchone()[0] - before
    log = [r for r in read_log() if r[1] <= ended]
    wait = [(b - a) * 1000 for a, b in log] or [0]
    stop(procs)
    return dict(tx=len(times), p50=statistics.median(times),
                p95=pct(times, .95), p99=pct(times, .99),
                sent_per_s=n / seconds, done_per_s=len(log) / seconds,
                backlog=n - len(log), wait_p50=statistics.median(wait),
                wait_p95=pct(wait, .95), wal_mb=float(used) / 1e6)


def save(path, rows):
    new = not Path(path).exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        if new:
            w.writeheader()
        w.writerows(rows)


def finished(path):
    """เงื่อนไขที่มีผลแล้วในไฟล์ เพื่อให้หยุดแล้วทำต่อได้"""
    if not Path(path).exists():
        return set()
    with open(path) as f:
        return {(r["round"], r["kind"], r.get("rate") or r["workers"])
                for r in csv.DictReader(f)}


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("mode", choices=["drain", "impact"])
    a.add_argument("--rounds", type=int, default=3)
    a.add_argument("--first-round", type=int, default=1)
    a.add_argument("--count", type=int, default=2000)
    a.add_argument("--workers", type=int, nargs="+", default=[1, 2, 4])
    a.add_argument("--history", type=int, default=0)
    a.add_argument("--rates", type=int, nargs="+",
                   default=[10, 50, 100, 200, 400])
    a.add_argument("--seconds", type=float, default=12)
    a.add_argument("--clients", type=int, default=4)
    a.add_argument("--think", type=float, default=0.02)
    a.add_argument("--interval", type=float, default=1,
                   help="ช่วงเวลาตรวจคิวเมื่อคิวว่าง (วินาที) ของ db_worker")
    a.add_argument("--kinds", nargs="+", default=["db", "redis"])
    a.add_argument("--output")
    o = a.parse_args()
    out = o.output or f"{o.mode}.csv"
    for r in range(o.first_round, o.first_round + o.rounds):
        if o.mode == "drain":
            plan = [(k, w) for k in o.kinds for w in o.workers]
        else:
            plan = [("none", 0)] + [(k, x) for k in o.kinds
                                    for x in o.rates]
        random.Random(r).shuffle(plan)      # สลับลำดับทุกรอบ
        for kind, x in plan:
            if (str(r), kind, str(x)) in finished(out):
                continue
            row = dict(round=r, kind=kind)
            if o.mode == "drain":
                put, get = drain(kind, x, o.count, o.history)
                row.update(workers=x, history=o.history, count=o.count,
                           enqueue_per_s=put, run_per_s=get)
            else:
                row.update(rate=x, workers=2)
                row.update(impact(kind, x, 2, o.seconds, o.clients, o.think,
                                  o.interval))
            row = {k: round(v, 2) if isinstance(v, float) else v
                   for k, v in row.items()}
            save(out, [row])
            print(row, flush=True)


if __name__ == "__main__":
    mp.set_start_method("spawn")
    main()
