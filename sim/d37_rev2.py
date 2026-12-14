"""Reverse-engineer boxes (both directions) on 15s data: valid legs (no extreme beyond in between) whose normal/fast/ext box matches top/bot/SL."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t/1000, timezone.utc).strftime('%m-%d %H:%M:%S')
K = {"normal": (0.786, 0.886, 0), "fast": (1.13, 1.27, 1), "ext": (1.27, 1.414, 1)}
def run(name, T, d, top, bot, sl, t0, tol=2.0, win=8):
    bs = [b for b in load("15s") if ms(t0) <= b[0] < ms(T)]
    hi = [b[2] for b in bs]; lo = [b[3] for b in bs]
    Hs = [i for i in range(len(bs)) if hi[i] == max(hi[max(0, i-win):i+win+1])]
    Ls = [i for i in range(len(bs)) if lo[i] == min(lo[max(0, i-win):i+win+1])]
    hits = []
    for h in Hs:
        for l in Ls:
            a, b_ = (h, l) if d == -1 else (l, h)
            if b_ <= a: continue
            if max(hi[a:b_+1]) > hi[h] or min(lo[a:b_+1]) < lo[l]: continue
            H, L = hi[h], lo[l]; R = H - L
            for kind, (k1, k2, fz) in K.items():
                if d == -1: z1, z2 = L + k1 * R, L + k2 * R; s = (z2 if fz else H) + 0.005 * R; tp, bt = z2, z1
                else: z1, z2 = H - k1 * R, H - k2 * R; s = (z2 if fz else L) - 0.005 * R; tp, bt = z1, z2
                if abs(tp - top) <= tol and abs(bt - bot) <= tol and abs(s - sl) <= tol:
                    hits.append((kind, "H", H, f(bs[h][0]), "L", L, f(bs[l][0]), round(R / L * 100, 3), round(tp, 1), round(bt, 1), round(s, 1)))
    print(name, len(hits)); [print("  ", x) for x in hits[:8]]
run("A17 숏 51307-51202 SL 51310", "2026-12-09T18:08:40Z", -1, 51307, 51202, 51310, "2026-12-08T00:00:00Z")
run("A21 숏 50988-50955 SL 50989", "2026-12-09T18:38:31Z", -1, 50988, 50955, 50989, "2026-12-09T00:00:00Z")
run("A22 롱 50594-50553 SL 50552", "2026-12-09T18:38:31Z", 1, 50594, 50553, 50552, "2026-12-09T00:00:00Z")
run("A3 롱 50487-50409 SL 50315", "2026-12-09T17:50:40Z", 1, 50487, 50409, 50315, "2026-12-09T00:00:00Z")
