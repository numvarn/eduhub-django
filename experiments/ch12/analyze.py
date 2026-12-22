"""สรุปผล factors.csv และ dose.csv เป็นมัธยฐาน 5 รอบ พร้อมช่วงต่ำสุดถึงสูงสุด"""
import csv
import math
import statistics as st
from collections import defaultdict


def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def show(values, digits=1):
    return (f"{st.median(values):.{digits}f} "
            f"({min(values):.{digits}f}-{max(values):.{digits}f})")


rows = [r for r in read("factors.csv") if r["users"] == "50"]
print("ผลของแต่ละปัจจัยต่ออัตราคำร้องขอที่ผู้ใช้ 50 คน 1 โพรเซส")
print("จับคู่ในรอบเดียวกันที่ปัจจัยอื่นเท่ากัน แล้วหาอัตราส่วน")
F = ["pg", "conn", "steps", "busy"]
for name, a, b in [("pg", "16", "18"), ("conn", "tcp", "socket"),
                   ("steps", "full", "short"),
                   ("busy", "0", "4"), ("busy", "0", "8")]:
    pair = defaultdict(dict)
    for r in rows:
        key = (r["round"],) + tuple(r[k] for k in F if k != name)
        pair[key][r[name]] = r
    rate = [float(p[b]["rate"]) / float(p[a]["rate"]) for p in pair.values()]
    p95 = [float(p[b]["p95_ms"]) / float(p[a]["p95_ms"])
           for p in pair.values()]
    g = math.exp(st.mean(map(math.log, rate)))
    print(f"  {name}: {a} -> {b}  n={len(rate)}  อัตราส่วนเฉลี่ยเรขาคณิต "
          f"{g:.3f}  ช่วง {min(rate):.2f}-{max(rate):.2f}  P95 x{st.median(p95):.2f}")

print("\nโพรเซสอื่นที่ใช้ CPU เต็มที่ (PostgreSQL 16 TCP ลำดับเต็ม) ผู้ใช้ 50 คน")
print("โพรเซส busy | P95 | คำร้องขอ/วินาที | CPU ms/คำร้องขอ | คอร์ที่ได้ใช้ | เกิน 150 ms")
g = defaultdict(list)
for r in read("dose.csv"):
    if r["users"] == "50":
        g[int(r["workers"]), int(r["busy"])].append(r)
for (w, b), v in sorted(g.items()):
    n = lambda k: [float(r[k]) for r in v]
    print(w, b, "|", show(n("p95_ms")), "|", show(n("rate"), 0), "|",
          show(n("cpu_ms_per_req"), 2), "|", show(n("cores_used"), 2), "|",
          sum(x > 150 for x in n("p95_ms")), "/", len(v))
print("\nอัตราตามจำนวนผู้ใช้ 1 โพรเซส")
h = defaultdict(list)
for r in read("dose.csv"):
    if r["workers"] == "1":
        h[int(r["busy"]), int(r["users"])].append(float(r["rate"]))
for b in sorted({k[0] for k in h}):
    print(b, [round(st.median(h[b, u])) for u in (1, 5, 10, 20, 50)])
print("ล้มเหลว:", sum(float(r["failed"]) for f in ("factors.csv", "dose.csv") for r in read(f)))
