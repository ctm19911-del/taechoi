"""Compare the stop-outs that spawn ext boxes: A13 (30s), D9 (15s), D14~D17 (15s). Parent fast box timeline."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP
from cuong import Sim, load, ms, TF_MIN
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t/1000, timezone.utc).strftime('%m-%d %H:%M:%S')
CASES = [("A13", "30s", "2026-12-09T00:00:00Z", "2026-12-09T17:34:00Z", 51104.4, 50590.7),
         ("D9", "15s", "2026-12-10T12:00:00Z", "2026-12-11T14:50:30Z", 47137.6, 46176.8),
         ("D14", "15s", "2026-12-10T12:00:00Z", "2026-12-11T16:44:00Z", 46689.4, 45620.9)]
for sid, tf, st, en, H, L in CASES:
    sim = Sim(EXP, TF_MIN[tf]); hist = {}
    for b in load(tf):
        if b[0] < ms(st): continue
        if b[0] > ms(en): break
        sim.step(*b)
        for o in sim.boxes:
            if abs(o.H - H) < 0.1 and abs(o.L - L) < 0.1 and o.fast:
                k = id(o); s = (o.fills, o.armed, o.done)
                if hist.get(k) != s:
                    hist[k] = s
                    print(f"{sid} {f(b[0])} {'ext ' if getattr(o,'ext',False) else 'fast'} {o.top:.1f}-{o.bot:.1f} lvl{o.lvl} born {f(o.born)} fills {o.fills} armed {int(o.armed)} done {int(o.done)} {o.endTxt} | 봉 H{b[2]} L{b[3]} C{b[4]} pos{sim.posSt[0]}", flush=True)
    print()
