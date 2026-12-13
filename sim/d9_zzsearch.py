"""Brute-force zigzag (same rule as Leg: reversal % + min bars) on several bar sizes: which (TF, dev, minBars) yields the D16 wave H≈47000 → L 45620.9."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, iso, ms
def zz(bars, dev, mb):
    d = 0; H = Hb = L = Lb = None; piv = []
    for i, (t, o, h, l, c, *_) in enumerate(bars):
        if H is None: H, Hb, L, Lb = h, i, l, i; continue
        if d >= 0 and h > H: H, Hb = h, i
        if d <= 0 and l < L: L, Lb = l, i
        if d == 0:
            if h >= L * (1 + dev) and i - Lb >= mb: d = 1; piv.append(("L", L, bars[Lb][0])); H, Hb = h, i
            elif l <= H * (1 - dev) and i - Hb >= mb: d = -1; piv.append(("H", H, bars[Hb][0])); L, Lb = l, i
        elif d == 1 and l <= H * (1 - dev) and i - Hb >= mb:
            piv.append(("H", H, bars[Hb][0])); d = -1; L, Lb = l, i
        elif d == -1 and h >= L * (1 + dev) and i - Lb >= mb:
            piv.append(("L", L, bars[Lb][0])); d = 1; H, Hb = h, i
    return piv
T0, T1 = ms("2026-12-10T12:00:00Z"), ms("2026-12-11T15:52:00Z")
for tf in ("15s", "30s", "1", "3", "5"):
    bars = [b for b in load(tf, "BTCUSDT") if T0 <= b[0] <= T1]
    for dev in [x / 100 for x in range(10, 151, 5)]:
        for mb in (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30, 36):
            p = zz(bars, dev / 100, mb)
            for a, b in zip(p, p[1:]):
                if a[0] == "H" and 46990 <= a[1] <= 47010 and b[0] == "L" and b[1] == 45620.9:
                    print(f"{tf:>3} dev {dev:.2f}% mb {mb:>2}: H {a[1]} @{iso(a[2])} -> L {b[1]} @{iso(b[2])}", flush=True)
