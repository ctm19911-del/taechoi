"""Hypothesis G: wave start = the LAST swing (before the wave end) whose following move broke the swing just before it.
Down wave ending at L: candidate swing highs Hk before L with Hk >= every high between Hk and L (valid leg);
qualifies if min low after Hk (up to L) < the swing low immediately preceding Hk. Pick the latest qualifying Hk.
Swings: wick zigzag (dev %) or n-bar pivots, on 15s / 1m / 3m bars. Report which params give the target start."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%H:%M:%S')
W = [("D7", -1, 47200.0, "2026-12-11T07:54:00Z"), ("D14", -1, 47000.0, "2026-12-11T15:06:00Z"),
     ("D5", 1, 46257.4, "2026-12-11T11:19:45Z")]   # (id, wave dir, target start price, wave end time)
def zz_swings(bs, dev):
    out, d, ei = [], 0, 0; hi = lo = 0
    for i, b in enumerate(bs):
        if d == 0:
            if b[2] > bs[hi][2]: hi = i
            if b[3] < bs[lo][3]: lo = i
            if b[2] >= bs[lo][3] * (1 + dev): out.append(("L", lo)); d, ei = 1, i
            elif b[3] <= bs[hi][2] * (1 - dev): out.append(("H", hi)); d, ei = -1, i
        elif d == 1:
            if b[2] > bs[ei][2]: ei = i
            if b[3] <= bs[ei][2] * (1 - dev): out.append(("H", ei)); d, ei = -1, i
        else:
            if b[3] < bs[ei][3]: ei = i
            if b[2] >= bs[ei][3] * (1 + dev): out.append(("L", ei)); d, ei = 1, i
    return out
def piv_swings(bs, n):
    hs = [b[2] for b in bs]; ls = [b[3] for b in bs]; out = []
    for c in range(n, len(bs) - n):
        if all(hs[c] > hs[j] for j in range(c - n, c)) and all(hs[c] >= hs[j] for j in range(c + 1, c + n + 1)): out.append(("H", c))
        if all(ls[c] < ls[j] for j in range(c - n, c)) and all(ls[c] <= ls[j] for j in range(c + 1, c + n + 1)): out.append(("L", c))
    return out
def pick(bs, sw, d, endi):
    # mirror for long waves
    hi = (lambda b: b[2]) if d == -1 else (lambda b: -b[3])
    lo = (lambda b: b[3]) if d == -1 else (lambda b: -b[2])
    K, J = ("H", "L") if d == -1 else ("L", "H")
    sw = [s for s in sw if s[1] < endi]
    best = None
    for k, (kind, i) in enumerate(sw):
        if kind != K: continue
        if max(hi(b) for b in bs[i:endi + 1]) > hi(bs[i]): continue          # not a valid leg start
        prev = [s for s in sw[:k] if s[0] == J]
        if not prev: continue
        pl = lo(bs[prev[-1][1]])
        if min(lo(b) for b in bs[i:endi + 1]) < pl: best = i                    # broke preceding opposite swing
    return best
for tf in ("15s", "1", "3"):
    allb = [b for b in load(tf) if b[0] >= ms("2026-12-10T18:00:00Z")]
    for sid, d, tgt, endt in W:
        bs = [b for b in allb if b[0] <= ms(endt)]; endi = len(bs) - 1
        ok, seen = [], {}
        params = [("zz", k / 100) for k in range(5, 201, 5)] + [("piv", n) for n in range(2, 61, 2)]
        for kind, p in params:
            sw = zz_swings(bs, p / 100) if kind == "zz" else piv_swings(bs, p)
            i = pick(bs, sw, d, endi)
            v = None if i is None else (bs[i][2] if d == -1 else bs[i][3])
            seen[(kind, p)] = (v, None if i is None else f(bs[i][0]))
            if v == tgt: ok.append(f"{kind}{p}")
        ex = "; ".join(f"{k}{p}→{v[0]}@{v[1]}" for (k, p), v in list(seen.items())[::8])
        print(f"[{tf:>3}] {sid} 목표 {tgt}: 맞는 파라미터 {ok if ok else '없음'}\n        예시 {ex}", flush=True)
