"""Add days of 1s bars (aggTrades) to the existing data/BTCUSDT_1s.csv and rebuild 10s/15s/30s. Usage: fetch_sec_add.py SYMBOL DAY [DAY...]"""
import csv, os, sys
from concurrent.futures import ThreadPoolExecutor
from fetch_sec import day, agg, save, D
sym, days = sys.argv[1], sys.argv[2:]
with ThreadPoolExecutor(4) as ex:
    new = [r for rows in ex.map(lambda d: day(sym, d), days) for r in rows]
old = [[int(r["t"]), float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"]), float(r["v"])]
       for r in csv.DictReader(open(os.path.join(D, f"{sym}_1s.csv")))]
m = {r[0]: r for r in old}
for r in new: m.setdefault(r[0], r)
rows = [m[k] for k in sorted(m)]
save(sym, rows, "1s"); save(sym, agg(rows, 10_000), "10s"); save(sym, agg(rows, 15_000), "15s"); save(sym, agg(rows, 30_000), "30s")
