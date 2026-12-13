"""Are the three non-extreme vertices extremes of another price series? For each TF and series
(wick, close, open, body edge) list the top bars in the leg window and where the vertex's bar ranks."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%H:%M:%S')
V = [("D7", -1, 47200.0, "2026-12-11T02:29:49", "2026-12-10T20:00:00", "2026-12-11T07:54:00"),
     ("D14", -1, 47000.0, "2026-12-11T11:27:15", "2026-12-11T08:00:00", "2026-12-11T15:06:00"),
     ("D5", 1, 46257.4, "2026-12-11T08:19:53", "2026-12-11T02:00:00", "2026-12-11T11:19:00")]
for sid, d, v, vt, a, z in V:
    print(f"=== {sid} 꼭짓점 {v} @{vt[11:]}  ({'고점' if d == -1 else '저점'}), 창 {a[11:16]}~{z[11:16]}")
    for tf in ("15s", "1", "3", "5", "15", "60"):
        bs = [b for b in load(tf) if ms(a + "Z") <= b[0] <= ms(z + "Z")]
        vb = [b for b in bs if b[0] <= ms(vt + "Z")][-1]
        ser = {"wick": (lambda b: b[2]) if d == -1 else (lambda b: b[3]),
               "close": lambda b: b[4], "open": lambda b: b[1],
               "body": (lambda b: max(b[1], b[4])) if d == -1 else (lambda b: min(b[1], b[4]))}
        out = []
        for nm, fn in ser.items():
            rk = sorted(bs, key=fn, reverse=(d == -1))
            pos = next(i for i, b in enumerate(rk) if b[0] == vb[0]) + 1
            out.append(f"{nm}: 1위 {f(rk[0][0])} {fn(rk[0]):.1f}(봉{'고' if d==-1 else '저'}가 {rk[0][2] if d==-1 else rk[0][3]}) / 꼭짓점봉 {pos}위 {fn(vb):.1f}")
        wickhit = (vb[2] if d == -1 else vb[3]) == v
        print(f"  [{tf:>3}] 꼭짓점봉 {f(vb[0])} O{vb[1]} H{vb[2]} L{vb[3]} C{vb[4]} 꼭짓점=봉{'고' if d==-1 else '저'}가:{wickhit}")
        for o in out: print("        ", o)
