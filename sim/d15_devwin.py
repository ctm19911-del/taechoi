"""Single-zigzag feasibility of each 15s D wave: the dev% window (lo, hi] in which a zigzag with reversal dev
has exactly these two consecutive pivots, using 15s bars and 3m bars (zzBase 3).
lo = largest counter-move inside the leg (must be skipped); hi = min(leg size, move into first point, reversal after
second point before screen time). 'into' = how far back you must go for the first point to be a pivot (history start)."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from score import read
from cuong import load, ms, iso
W = {"D5": (1, 47137.6, 46257.4), "D6": (1, 46689.4, 46321.0), "D7": (-1, 47200.0, 46176.8),
     "D12": (-1, 46360.5, 46108.1), "D14": (-1, 47000.0, 45620.9), "D15": (1, 46992.2, 46321.0)}
rows = {r["id"]: r for r in read("/home/user/cuong/samples.csv")}
for tf in ("15s", "3"):
    bars = load(tf)
    print(f"--- {tf} bars")
    for sid, (d, H, L) in W.items():
        T = ms(rows[sid]["screen_utc"])
        bs = [b for b in bars if b[0] < T and b[0] >= ms("2026-12-10T00:00:00Z")]
        hb = max(i for i, b in enumerate(bs) if abs(b[2] - H) < 0.05 and True) if any(abs(b[2]-H)<0.05 for b in bs) else None
        lb = max(i for i, b in enumerate(bs) if abs(b[3] - L) < 0.05) if any(abs(b[3]-L)<0.05 for b in bs) else None
        if hb is None or lb is None: print(sid, "점 없음", hb, lb); continue
        a, z = (lb, hb) if d == 1 else (hb, lb)   # long box: leg L->H ; short: H->L
        # inner largest counter-move
        inner = 0.0
        if d == 1:
            mx = bs[a][2]
            for b in bs[a:z + 1]:
                mx = max(mx, b[2]); inner = max(inner, (mx - b[3]) / mx * 100)
            for b in bs[a:z+1]: pass
        else:
            mn = bs[a][3]
            for b in bs[a:z + 1]:
                mn = min(mn, b[3]); inner = max(inner, (b[2] - mn) / mn * 100)
        leg = (H - L) / (L if d == 1 else H) * 100
        # reversal after second point until T
        post = bs[z + 1:]
        rev = ((H - min(b[3] for b in post)) / H * 100) if d == 1 else ((max(b[2] for b in post) - L) / L * 100)
        # move into first point: walk back from a until price exceeds first point (then first point is not extreme);
        # record largest move into it seen before being exceeded
        into, k, exceeded = 0.0, a - 1, None
        P = bs[a][3] if d == 1 else bs[a][2]
        while k >= 0:
            b = bs[k]
            if (d == 1 and b[3] < P) or (d == -1 and b[2] > P): exceeded = b[0]; break
            into = max(into, ((b[2] - P) / P * 100) if d == 1 else ((P - b[3]) / P * 100))
            k -= 1
        hi = min(leg, rev, into)
        print(f"{sid} {'L→H' if d==1 else 'H→L'} {iso(bs[a][0])}→{iso(bs[z][0])} 다리 {leg:.2f}% 내부역행 {inner:.2f}% 이후반전 {rev:.2f}% "
              f"진입 {into:.2f}%(첫점보다 더 {'낮은' if d==1 else '높은'} 가격 {iso(exceeded)}) → dev 창 ({inner:.2f}, {hi:.2f}] {'가능' if inner < hi else '불가(단일 지그재그)'}")
