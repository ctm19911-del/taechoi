"""Reverse-engineer Cuong's gray short boxes (16:23 ≈47051-47114, 16:35/16:43 47114-47178 SL 47180) on 15s data:
any valid down leg H->L (H before L, nothing beyond in between) whose normal/fast/ext box matches."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t/1000, timezone.utc).strftime('%m-%d %H:%M:%S')
T = ms("2026-12-11T16:43:00Z")
bs = [b for b in load("15s") if ms("2026-12-10T00:00:00Z") <= b[0] < T]
import numpy as np
hi = np.array([b[2] for b in bs]); lo = np.array([b[3] for b in bs])
# candidate extremes: local 20-bar swing points to keep it small
Hs = [i for i in range(len(bs)) if hi[i] == hi[max(0, i-40):i+41].max() and hi[i] > 46600]
Ls = [i for i in range(len(bs)) if lo[i] == lo[max(0, i-40):i+41].min() and lo[i] < 46600]
K = {"normal": (0.786, 0.886, "H"), "fast": (1.13, 1.27, "z2"), "ext": (1.27, 1.414, "z2")}
targets = [("16:23 회색", 47114, 47051, None, 6), ("16:35·43 회색", 47178, 47114, 47180, 3)]
for name, top, bot, sl, tol in targets:
    hits = []
    for h in Hs:
        for l in Ls:
            if l <= h: continue
            if hi[h:l+1].max() > hi[h] or lo[h:l+1].min() < lo[l]: continue
            H, L = hi[h], lo[l]; R = H - L
            for kind, (a, b, sb) in K.items():
                z1, z2 = L + a * R, L + b * R
                s = (H if sb == "H" else z2) + 0.005 * R
                if abs(z2 - top) <= tol and abs(z1 - bot) <= tol and (sl is None or abs(s - sl) <= 3):
                    hits.append((kind, H, f(bs[h][0]), L, f(bs[l][0]), round(z1, 1), round(z2, 1), round(s, 1)))
    print(name, len(hits)); [print("  ", x) for x in hits[:12]]
