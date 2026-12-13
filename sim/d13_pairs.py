"""For each 15s D row, list valid legs (H = max, L = min of the span between them, 15s bars) whose normal/fast box
matches the read top/bottom within 2 points (+5 for an 'x' digit) and SL within 2.5 (SL skipped when it is 평단)."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
import numpy as np
from score import read, px
from cuong import load, ms, iso
from d9_zzsearch import zz
rows = {r["id"]: r for r in read("/home/user/cuong/samples.csv")}
ids = sys.argv[1].split(",") if len(sys.argv) > 1 else ["D5", "D6", "D7", "D9", "D12", "D14", "D15"]
allb = load("15s")
for sid in ids:
    r = rows[sid]; T = ms(r["screen_utc"]); d = 1 if r["dir"] == "long" else -1
    bars = [b for b in allb if ms("2026-12-10T00:00:00Z") <= b[0] < T]
    ts = np.array([b[0] for b in bars]); hi = np.array([b[2] for b in bars]); lo = np.array([b[3] for b in bars])
    idx = {t: i for i, t in enumerate(ts)}
    piv = zz(bars, 0.001, 1)
    hs = [(p[1], idx[p[2]]) for p in piv if p[0] == "H"] + [(hi[-1], len(bars) - 1)]
    ls = [(p[1], idx[p[2]]) for p in piv if p[0] == "L"] + [(lo[-1], len(bars) - 1)]
    top = px(r["top"])[0]; bot = px(r["bottom"])[0]
    tt = 2 + (5 if r["top"].endswith("x") else 0); bt = 2 + (5 if r["bottom"].endswith("x") else 0)
    sl = float(r["sl"]) if r["sl"] else None
    avgSL = "평단" in r["notes"] or "불타기" in r["text"]
    hits = []
    for kind, k1, k2 in (("normal", 0.786, 0.886), ("fast", 1.13, 1.27)):
        for H, hb in hs:
            for L, lb in ls:
                R = H - L
                if R <= 0 or (d == 1 and not lb < hb) or (d == -1 and not hb < lb): continue
                if d == 1: z1, z2 = H - k1 * R, H - k2 * R; s = (L if kind == "normal" else z2) - 0.005 * R
                else: z1, z2 = L + k1 * R, L + k2 * R; s = (H if kind == "normal" else z2) + 0.005 * R
                t_, b_ = max(z1, z2), min(z1, z2)
                if abs(t_ - top) > tt or abs(b_ - bot) > bt or (sl is not None and not avgSL and abs(s - sl) > 2.5): continue
                a, b2 = min(hb, lb), max(hb, lb)
                if hi[a:b2 + 1].max() > H or lo[a:b2 + 1].min() < L: continue
                hits.append((kind, H, iso(ts[hb]), L, iso(ts[lb]), round(t_, 1), round(b_, 1), round(s, 1)))
    print(f"{sid} {r['dir']} {r['shown']} {r['top']}-{r['bottom']} sl {r['sl']} f{r['fills']} @ {r['screen_utc'][11:19]}: {len(hits)} 후보", flush=True)
    for x in hits[:10]: print("   ", x, flush=True)
