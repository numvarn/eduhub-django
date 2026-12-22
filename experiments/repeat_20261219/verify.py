"""Run with Python 3.12+ from any directory. Reads only the archived CSV files."""
from pathlib import Path
import math, statistics as st, csv
from collections import defaultdict
root=Path(__file__).resolve().parent
def read(name):
    with (root/(name+'.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f))[1:]
def groups(rows):
    out=defaultdict(list)
    for row in rows:
        out[tuple(row[:2])].append(row)
    return out
def check(test, message):
    if not test:
        raise ValueError(message)
def verify():
    for name in ('fetch','delay'):
        raw=groups(read(name+'_raw'))
        check(len(raw)==len(read(name))==8,name)
        for row in read(name):
            data=raw[tuple(row[:2])]
            check(sorted(int(r[2]) for r in data)==list(range(1,11)),row)
            q1,m,q3=st.quantiles([float(r[3]) for r in data],n=4)
            # CSV times and statistics were independently rounded to 0.001 ms.
            check(abs(m-float(row[3]))<=.00101 and abs(q3-q1-float(row[4]))<=.00201,row)
            print(name,*row[:5])
    stock=groups(read('stock'))
    check(len(stock)==8,'stock')
    for key,data in stock.items():
        check(sorted(int(r[2]) for r in data)==list(range(1,11)),key)
        check(all(sum(map(int,r[3:6]))==20 for r in data),key)
        print(*key, st.median(float(r[-1]) for r in data),sorted(set(tuple(r[3:7]) for r in data)))
    for name in ('load_up','load_down'):
        by=groups(read(name))
        check(set(by)=={(w,u) for w in ('1','4') for u in ('5','50')},name)
        for key,data in by.items():
            check(sorted(int(r[2]) for r in data)==[1,2,3,4,5],key)
            for r in data:
                rate,fail,total,ok,wall,mean,L=map(float,r[5:])
                check(total==600 and 0<ok<=total and 0<L<=int(key[1])+1e-6,r)
                check(math.isclose(rate,ok/wall) and math.isclose(fail,100*(total-ok)/total),r)
                check(math.isclose(rate*mean/1000,L,rel_tol=1e-10),r)
            print(name,*key,'P95, rate, W, L:',*(round(st.median(float(r[i]) for r in data),3) for i in (4,5,10,11)))
if __name__=='__main__':
    verify()
