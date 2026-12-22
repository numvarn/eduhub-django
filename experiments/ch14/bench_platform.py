"""วัดเวลาตอบสนองของเว็บทีละคำร้องขอ (บทที่ 14)

ตัวอย่าง:
  python bench_platform.py https://example.com/healthz/ --mode warm
  python bench_platform.py https://example.com/healthz/ --mode cold \
      --rounds 2 --rest 960
"""
import argparse
import csv
import statistics
import time
import urllib.error
import urllib.request


def fetch(url, timeout):
    """คืนค่ารหัสสถานะและเวลาที่ใช้เป็นมิลลิวินาที"""
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            resp.read()
            status = resp.status
    except urllib.error.HTTPError as err:
        status = err.code
    except (urllib.error.URLError, TimeoutError):
        status = 0
    return status, (time.perf_counter() - start) * 1000


def p95(values):
    ordered = sorted(values)
    return ordered[max(0, round(0.95 * len(ordered)) - 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--mode", choices=["warm", "cold"],
                    default="warm")
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--skip", type=int, default=2)
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--rest", type=int, default=960,
                    help="วินาทีที่พักก่อนวัดในโหมด cold")
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--out", default="bench_result.csv")
    args = ap.parse_args()

    rows = []
    for rnd in range(1, args.rounds + 1):
        if args.mode == "cold":
            time.sleep(args.rest)
            plan = [("cold", 1)]
        else:
            plan = [("skip", args.skip), ("warm", args.n)]
        for kind, count in plan:
            for _ in range(count):
                status, ms = fetch(args.url, args.timeout)
                rows.append([rnd, kind, status, round(ms, 1)])

    with open(args.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["round", "kind", "status", "ms"])
        w.writerows(rows)

    kind = "cold" if args.mode == "cold" else "warm"
    ok = [r[3] for r in rows if r[1] == kind and r[2] == 200]
    failed = sum(1 for r in rows if r[1] == kind and r[2] != 200)
    print(f"{args.mode}: ok={len(ok)} failed={failed}")
    if ok:
        print(f"median={statistics.median(ok):.0f} ms "
              f"p95={p95(ok):.0f} ms")


if __name__ == "__main__":
    main()
