"""Download Binance USDT-M BTCUSDT 1m klines from data.binance.vision (daily zips)
and aggregate to 5m/15m/30m/1h. Output: data/BTCUSDT_{iv}.csv with t(ms),o,h,l,c,v."""
import csv, io, os, sys, urllib.request, zipfile
from datetime import date, timedelta

URL = "https://data.binance.vision/data/futures/um/daily/klines/{s}/1m/{s}-1m-{d}.zip"
SYM = "BTCUSDT"
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
START = date(2026, 10, 15)

def day(d):
    try:
        raw = urllib.request.urlopen(URL.format(s=SYM, d=d.isoformat()), timeout=60).read()
    except Exception as e:
        print("skip", d, e, file=sys.stderr); return []
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        txt = z.read(z.namelist()[0]).decode()
    rows = []
    for r in csv.reader(io.StringIO(txt)):
        if not r[0].isdigit():  # header
            continue
        rows.append([int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])])
    return rows

def agg(rows, ms):
    out = []
    for r in rows:
        b = r[0] - r[0] % ms
        if out and out[-1][0] == b:
            o = out[-1]; o[2] = max(o[2], r[2]); o[3] = min(o[3], r[3]); o[4] = r[4]; o[5] += r[5]
        else:
            out.append([b, r[1], r[2], r[3], r[4], r[5]])
    return out

def save(rows, iv):
    p = os.path.join(D, f"{SYM}_{iv}.csv")
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["t", "o", "h", "l", "c", "v"])
        w.writerows([[r[0], r[1], r[2], r[3], r[4], round(r[5], 3)] for r in rows])
    print(iv, len(rows), "bars", p)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        SYM = sys.argv[1]
    os.makedirs(D, exist_ok=True)
    rows, d = [], START
    while d < date.today():
        rows += day(d); d += timedelta(days=1)
    rows.sort()
    save(rows, "1m")
    for iv, ms in [("2m", 120_000), ("3m", 180_000), ("5m", 300_000), ("15m", 900_000), ("30m", 1_800_000), ("1h", 3_600_000), ("4h", 14_400_000)]:
        save(agg(rows, ms), iv)
