"""G' dev windows divided by ATR(14)% at each vertex bar (Wilder RMA, % of close) -> k windows; do they intersect?
Windows widened by half the 0.05 grid step on each side."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
V = {"D7": "2026-12-11T02:29:49Z", "D14": "2026-12-11T11:27:15Z", "D5": "2026-12-11T08:19:53Z"}
G = {"15s": {"D7": [(0.60, 0.85)], "D14": [(0.15, 0.30)], "D5": [(0.30, 0.35)]},
     "1":   {"D7": [(0.60, 0.85)], "D14": [(0.25, 0.30)], "D5": [(0.30, 0.35)]},
     "3":   {"D7": [(0.60, 0.85)], "D14": [(0.05, 0.05), (0.20, 0.20)], "D5": [(0.30, 0.35)]}}
for tf, rows in G.items():
    bs = [b for b in load(tf) if b[0] >= ms("2026-12-10T12:00:00Z")]
    atr, prev = None, None; A = {}
    for b in bs:
        tr = b[2] - b[3] if prev is None else max(b[2] - b[3], abs(b[2] - prev), abs(b[3] - prev))
        atr = tr if atr is None else (atr * 13 + tr) / 14
        prev = b[4]
        for sid, t in V.items():
            if b[0] <= ms(t): A[sid] = atr / b[4] * 100
    ks = {}
    for sid, wins in rows.items():
        ks[sid] = [((lo - 0.025) / A[sid], (hi + 0.025) / A[sid]) for lo, hi in wins]
    print(f"[{tf}] ATR14% " + ", ".join(f"{s} {A[s]:.4f}" for s in V) + " | k: " +
          " / ".join(f"{s} " + " ∪ ".join(f"{a:.2f}~{b:.2f}" for a, b in w) for s, w in ks.items()))
    lo = max(min(a for a, b in w) for w in ks.values()); hi = min(max(b for a, b in w) for w in ks.values())
    # exact intersection over union-of-intervals
    import itertools
    inter = []
    for combo in itertools.product(*ks.values()):
        a = max(x[0] for x in combo); b = min(x[1] for x in combo)
        if a <= b: inter.append((a, b))
    print("     공통 k:", ", ".join(f"{a:.2f}~{b:.2f}" for a, b in inter) or "없음")
