"""Hypothesis F: zigzag vertices chosen on TF-X closes, box level = that bar's wick (high for H, low for L).
For each TF and reversal % (grid), run a close-based zigzag from 12-10 00:00 and check whether the target wave
(H bar wick, L bar wick) appears as two consecutive pivots, confirmed before screen time."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%m-%d %H:%M')
# id, dir(+1 long = leg L->H), H, L, screen time
W = [("D7", -1, 47200.0, 46176.8, "2026-12-11T14:35:24Z"), ("D5", 1, 47137.6, 46257.4, "2026-12-11T14:28:24Z"),
     ("D14", -1, 47000.0, 45620.9, "2026-12-11T16:12:24Z"), ("D16", -1, 47000.0, 45620.9, "2026-12-11T16:22:24Z")]
def zz(bars, dev):
    piv = []  # (kind, bar index, confirm index)
    d, ei = 0, 0
    hi_i = lo_i = 0
    for i, b in enumerate(bars):
        c = b[4]
        if d == 0:
            if c > bars[hi_i][4]: hi_i = i
            if c < bars[lo_i][4]: lo_i = i
            if c >= bars[lo_i][4] * (1 + dev): d, ei = 1, i; piv.append(("L", lo_i, i))
            elif c <= bars[hi_i][4] * (1 - dev): d, ei = -1, i; piv.append(("H", hi_i, i))
        elif d == 1:
            if c > bars[ei][4]: ei = i
            elif c <= bars[ei][4] * (1 - dev): piv.append(("H", ei, i)); d, ei = -1, i
        else:
            if c < bars[ei][4]: ei = i
            elif c >= bars[ei][4] * (1 + dev): piv.append(("L", ei, i)); d, ei = 1, i
    return piv
for tf in ("1", "3", "5", "15"):
    allb = [b for b in load(tf) if b[0] >= ms("2026-12-10T00:00:00Z")]
    for sid, d, H, L, scr in W:
        T = ms(scr); bars = [b for b in allb if b[0] + 0 < T - (T % (int(float(tf)) * 60000))]  # closed bars only
        hits = []
        for k in range(15, 301):
            dev = k / 10000 * 10  # 0.15% .. 3.00% step 0.01
            p = zz(bars, dev / 100 if False else k / 10000)
            for a, b2 in zip(p, p[1:]):
                first, second = (a, b2)
                if d == -1 and first[0] == "H" and second[0] == "L" and bars[first[1]][2] == H and bars[second[1]][3] == L:
                    hits.append((k / 100, f(bars[first[1]][0]), f(bars[second[1]][0]), f(bars[second[2]][0])))
                if d == 1 and first[0] == "L" and second[0] == "H" and bars[first[1]][3] == L and bars[second[1]][2] == H:
                    hits.append((k / 100, f(bars[first[1]][0]), f(bars[second[1]][0]), f(bars[second[2]][0])))
        rng = f"dev {hits[0][0]:.2f}~{hits[-1][0]:.2f}% ({len(hits)}칸) 예: 첫점봉 {hits[0][1]} 끝점봉 {hits[0][2]} 확정 {hits[0][3]}" if hits else "없음"
        print(f"[{tf:>2}분 종가] {sid}: {rng}", flush=True)
