"""data/BTCUSDT_1m.csv 를 data.binance.vision 일별 압축(무기한 1분봉)으로 이어 붙이고,
2m/3m/5m/15m/30m/1h/4h/1d 를 1분봉에서 다시 만든다(기존 범위는 그대로, 뒤만 추가).
4h·1d 는 기존 파일(긴 이력)을 유지하고 1분봉으로 만든 새 봉만 덧붙인다.
사용: python3 sim/update_data.py   (받을 수 있는 날까지 받고 멈춤)
"""
import csv, io, os, subprocess, sys, zipfile
from datetime import date, datetime, timedelta, timezone

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
URL = "https://data.binance.vision/data/futures/um/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{}.zip"
AGG = {"2m": 2, "3m": 3, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "4h": 240, "1d": 1440}


def read(p):
    with open(p) as f:
        r = csv.reader(f); next(r)
        return [[int(x[0])] + x[1:] for x in r]


def write(p, rows):
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["t", "o", "h", "l", "c", "v"]); w.writerows(rows)


def fetch(d):
    r = subprocess.run(["curl", "-sf", URL.format(d.isoformat())], capture_output=True)
    if r.returncode or not r.stdout:
        return None
    with zipfile.ZipFile(io.BytesIO(r.stdout)) as z:
        txt = z.read(z.namelist()[0]).decode()
    return [[int(x[0])] + x[1:6] for x in csv.reader(io.StringIO(txt)) if x[0].isdigit()]


def main():
    p1 = os.path.join(D, "BTCUSDT_1m.csv")
    m1 = read(p1)
    last = m1[-1][0]
    d = datetime.fromtimestamp(last / 1000, timezone.utc).date() + timedelta(days=1)
    new = []
    while d < date.today() + timedelta(days=1):
        rows = fetch(d)
        if rows is None:
            break
        new += rows; d += timedelta(days=1)
    if not new:
        print("새 1분봉 없음 (마지막", datetime.fromtimestamp(last / 1000, timezone.utc), ")"); return
    m1 += [r for r in new if r[0] > last]
    write(p1, m1)
    print("1m 추가", len(new), "봉, 끝", datetime.fromtimestamp(m1[-1][0] / 1000, timezone.utc))
    for iv, mn in AGG.items():
        p = os.path.join(D, f"BTCUSDT_{iv}.csv")
        old = read(p)
        ms = mn * 60000
        cut = old[-1][0] if old else -1  # 마지막 봉은 미완성일 수 있으니 다시 만든다
        keep = [r for r in old if r[0] < cut]
        out = []
        for r in m1:
            b = r[0] - r[0] % ms
            if b < cut:
                continue
            o, h, l, c, v = float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])
            if out and out[-1][0] == b:
                x = out[-1]; x[2] = max(x[2], h); x[3] = min(x[3], l); x[4] = c; x[5] += v
            else:
                out.append([b, o, h, l, c, v])
        out = [[x[0], x[1], x[2], x[3], x[4], round(x[5], 3)] for x in out]
        write(p, keep + out)
        print(iv, "끝", datetime.fromtimestamp((keep + out)[-1][0] / 1000, timezone.utc))


if __name__ == "__main__":
    main()
