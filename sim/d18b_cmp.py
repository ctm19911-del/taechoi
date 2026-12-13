"""Vertex bar vs nearest earlier 'beating' wick (competitor) in each series/TF: does any series put the vertex on top?"""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
C = [("D7", -1, "2026-12-11T02:29:49Z", "2026-12-11T02:02:30Z", "2026-12-11T07:54:00Z"),
     ("D14", -1, "2026-12-11T11:27:15Z", "2026-12-11T11:19:59Z", "2026-12-11T15:06:00Z"),
     ("D5", 1, "2026-12-11T08:19:53Z", "2026-12-11T08:03:45Z", "2026-12-11T11:19:00Z")]
for sid, d, vt, ct, end in C:
    line = []
    for tf in ("15s", "1", "3", "5", "15", "60"):
        bs = load(tf); vb = [b for b in bs if b[0] <= ms(vt)][-1]; cb = [b for b in bs if b[0] <= ms(ct)][-1]
        if vb[0] == cb[0]: line.append(f"{tf}:같은봉"); continue
        seg = [b for b in bs if cb[0] <= b[0] <= ms(end)]
        r = []
        for nm, fn in (("종가", lambda b: b[4]), ("시가", lambda b: b[1]), ("몸통", lambda b: max(b[1], b[4]) if d == -1 else min(b[1], b[4]))):
            best = max(seg, key=fn) if d == -1 else min(seg, key=fn)
            r.append(f"{nm}{'✓' if best[0] == vb[0] else '✗'}")
        line.append(f"{tf}:" + "".join(r))
    print(sid, " | ".join(line))
