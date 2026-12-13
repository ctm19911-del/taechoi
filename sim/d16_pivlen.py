"""Pivot-mode (useZigzag off) feasibility: pivot high/low of length n (left n strict, right n non-strict, as Leg._pivots).
For each wave and bar size, list n where: both points are pivots, the first point is the LAST pivot of its kind
before the second point, and the second point is confirmed (b + n) before screen time."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from score import read
from cuong import load, ms, iso
W = {"D5": (1, 47137.6, 46257.4), "D6": (1, 46689.4, 46321.0), "D7": (-1, 47200.0, 46176.8),
     "D12": (-1, 46360.5, 46108.1), "D14": (-1, 47000.0, 45620.9), "D15": (1, 46992.2, 46321.0), "D16": (-1, 47000.0, 45620.9)}
rows = {r["id"]: r for r in read("/home/user/cuong/samples.csv")}
for tf in sys.argv[1].split(","):
    bars = [b for b in load(tf) if b[0] >= ms("2026-12-10T12:00:00Z")]
    hs = [b[2] for b in bars]; ls = [b[3] for b in bars]
    print(f"--- {tf}")
    for sid, (d, H, L) in W.items():
        T = ms(rows[sid]["screen_utc"]); nT = max(i for i, b in enumerate(bars) if b[0] < T)
        hb = max(i for i in range(nT + 1) if abs(hs[i] - H) < 0.05); lb = max(i for i in range(nT + 1) if abs(ls[i] - L) < 0.05)
        ok = []
        for n in range(2, 400):
            def ph(c): return c - n >= 0 and c + n <= nT and all(hs[c] > hs[j] for j in range(c - n, c)) and all(hs[c] >= hs[j] for j in range(c + 1, c + n + 1))
            def pl(c): return c - n >= 0 and c + n <= nT and all(ls[c] < ls[j] for j in range(c - n, c)) and all(ls[c] <= ls[j] for j in range(c + 1, c + n + 1))
            a, z = (lb, hb) if d == 1 else (hb, lb)
            first, second, f2 = (pl, ph, pl) if d == 1 else (ph, pl, ph)
            if not (first(a) and second(z)): continue
            # first point must be the latest pivot of its kind known when second confirms (z+n)
            later = [c for c in range(a + 1, min(z + n, nT) - n + 1) if f2(c)]
            if later: continue
            ok.append(n)
        print(f"{sid} n = {ok[:3]}..{ok[-3:] if ok else ''} ({len(ok)}개)" if ok else f"{sid} 없음")
