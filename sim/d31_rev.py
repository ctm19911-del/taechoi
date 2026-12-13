"""Reverse-engineer short boxes on 15s data (12-11): any valid down leg H->L (H before L, nothing beyond in between) whose normal/fast/ext box matches top/bot/SL."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t/1000, timezone.utc).strftime('%m-%d %H:%M:%S')
K = {"normal": (0.786, 0.886, "H"), "fast": (1.13, 1.27, "z2"), "ext": (1.27, 1.414, "z2")}
def run(name, T, top, bot, sl, tol=2.0, win=12):
    bs = [b for b in load("15s") if ms("2026-12-10T00:00:00Z") <= b[0] < ms(T)]
    hi = [b[2] for b in bs]; lo = [b[3] for b in bs]
    Hs = [i for i in range(len(bs)) if hi[i] == max(hi[max(0, i-win):i+win+1])]
    Ls = [i for i in range(len(bs)) if lo[i] == min(lo[max(0, i-win):i+win+1])]
    hits = []
    for h in Hs:
        for l in Ls:
            if l <= h: continue
            if max(hi[h:l+1]) > hi[h] or min(lo[h:l+1]) < lo[l]: continue
            H, L = hi[h], lo[l]; R = H - L
            for kind, (a, b, sb) in K.items():
                z1, z2 = L + a * R, L + b * R; s = (H if sb == "H" else z2) + 0.005 * R
                if abs(z2 - top) <= tol and abs(z1 - bot) <= tol and abs(s - sl) <= tol:
                    hits.append((kind, H, f(bs[h][0]), L, f(bs[l][0]), round(R / L * 100, 3), round(z1, 1), round(z2, 1), round(s, 1)))
    print(name, len(hits)); [print("  ", x) for x in hits[:10]]
run("15:53 숏 46592-46625 SL 46626", "2026-12-11T15:53:00Z", 46625, 46592, 46626)
run("15:31 숏 46306-46332 SL 46362 (D12)", "2026-12-11T15:31:24Z", 46332, 46306, 46362)
run("16:35 메인 46705-46843 SL 47007", "2026-12-11T16:35:00Z", 46843, 46705, 47007)
