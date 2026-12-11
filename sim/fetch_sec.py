"""Build 1s bars from Binance USDT-M aggTrades (data.binance.vision), then 10s/15s/30s bars.
Usage: python3 fetch_sec.py SYMBOL DAY [DAY...]  -> data/{SYMBOL}_1s.csv, _15s.csv, _30s.csv"""
import csv, io, os, sys, urllib.request, zipfile

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
URL = "https://data.binance.vision/data/futures/um/daily/aggTrades/{s}/{s}-aggTrades-{d}.zip"

def day(sym, d):
    raw = urllib.request.urlopen(URL.format(s=sym, d=d), timeout=300).read()
    bars = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open(z.namelist()[0]) as f:
        for r in csv.reader(io.TextIOWrapper(f)):
            if not r[0].isdigit():
                continue
            p, q, t = float(r[1]), float(r[2]), int(r[5])
            b = t - t % 1000
            x = bars.get(b)
            if x is None:
                bars[b] = [b, p, p, p, p, q]
            else:
                if p > x[2]: x[2] = p
                if p < x[3]: x[3] = p
                x[4] = p; x[5] += q
    print(sym, d, len(bars), "1s bars", flush=True)
    return [bars[k] for k in sorted(bars)]

def agg(rows, ms):
    out = []
    for r in rows:
        b = r[0] - r[0] % ms
        if out and out[-1][0] == b:
            o = out[-1]; o[2] = max(o[2], r[2]); o[3] = min(o[3], r[3]); o[4] = r[4]; o[5] += r[5]
        else:
            out.append([b, r[1], r[2], r[3], r[4], r[5]])
    return out

def save(sym, rows, iv):
    p = os.path.join(D, f"{sym}_{iv}.csv")
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["t", "o", "h", "l", "c", "v"])
        w.writerows([[r[0], r[1], r[2], r[3], r[4], round(r[5], 3)] for r in rows])
    print(iv, len(rows), p)

if __name__ == "__main__":
    sym, days = sys.argv[1], sys.argv[2:]
    rows = []
    for d in days:
        rows += day(sym, d)
    save(sym, rows, "1s")
    save(sym, agg(rows, 10_000), "10s")
    save(sym, agg(rows, 15_000), "15s")
    save(sym, agg(rows, 30_000), "30s")
