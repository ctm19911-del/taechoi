"""For each 15s D row, list swing-point pairs (from a fine zigzag on 15s bars) whose normal/fast box matches top/bottom (+SL) within ±0.05%."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from score import read, px
from cuong import load, ms, iso
from d9_zzsearch import zz
rows = {r["id"]: r for r in read("/home/user/cuong/samples.csv")}
ids = sys.argv[1].split(",") if len(sys.argv) > 1 else ["D5", "D6", "D7", "D9", "D12", "D14", "D15"]
for sid in ids:
    r = rows[sid]; T = ms(r["screen_utc"]); d = 1 if r["dir"] == "long" else -1
    bars = [b for b in load("15s") if ms("2026-12-09T00:00:00Z") <= b[0] < T]
    piv = zz(bars, 0.0005, 1)  # 0.05% zigzag: nearly every swing
    piv += [("H", max(b[2] for b in bars[-4:]), bars[-1][0]), ("L", min(b[3] for b in bars[-4:]), bars[-1][0])]  # running extreme
    top, tt = px(r["top"]); bot, bt = px(r["bottom"]); tt = 2 + (5 if r["top"].endswith("x") else 0); bt = 2 + (5 if r["bottom"].endswith("x") else 0); sl = float(r["sl"]) if r["sl"] else None
    hs = [p for p in piv if p[0] == "H"]; ls = [p for p in piv if p[0] == "L"]
    hits = []
    for kind, k1, k2 in (("normal", 0.786, 0.886), ("fast", 1.13, 1.27)):
        for h in hs:
            for l in ls:
                H, L = h[1], l[1]; R = H - L
                if R <= 0: continue
                if d == 1:
                    if not (l[2] < h[2]): continue
                    z1, z2 = H - k1 * R, H - k2 * R; s = (L if kind == "normal" else z2) - 0.005 * R
                else:
                    if not (h[2] < l[2]): continue
                    z1, z2 = L + k1 * R, L + k2 * R; s = (H if kind == "normal" else z2) + 0.005 * R
                t_, b_ = max(z1, z2), min(z1, z2)
                a, b2 = sorted((h[2], l[2]))
                seg = [x for x in bars if a <= x[0] <= b2]
                if not seg or max(x[2] for x in seg) > H or min(x[3] for x in seg) < L: continue
                if abs(t_ - top) <= tt and abs(b_ - bot) <= bt and (sl is None or "평단" in r["notes"] + r["text"] or abs(s - sl) <= 2.5):
                    hits.append((kind, H, iso(h[2]), L, iso(l[2]), round(t_, 1), round(b_, 1), round(s, 1)))
    print(f"{sid} {r['dir']} {r['top']}-{r['bottom']} sl {r['sl']} @ {r['screen_utc'][11:19]}: {len(hits)} 후보")
    for x in hits[-8:]: print("   ", x)
