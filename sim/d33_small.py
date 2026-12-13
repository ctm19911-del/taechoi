"""With zzBaseRaw / minLegSecK: does the 15s model (start 11:22) build Cuong's small-wave boxes (D12 15:31, 15:53 fast) and what is shown."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP
from cuong import Sim, load, ms, TF_MIN
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t/1000, timezone.utc).strftime('%H:%M:%S')
W = [(46360.5, 46108.1), (46560.6, 46321.0)]
CHK = {ms("2026-12-11T15:31:15Z"): "15:31", ms("2026-12-11T15:52:45Z"): "15:53", ms("2026-12-11T16:12:00Z"): "16:12", ms("2026-12-11T16:35:00Z"): "16:35"}
for x in [json.loads(a) for a in sys.argv[1:]]:
    sim = Sim({**EXP, **x}, TF_MIN["15s"]); seen = set(); print(x)
    for b in load("15s"):
        if b[0] < ms("2026-12-11T11:22:00Z"): continue
        if b[0] > ms("2026-12-11T16:35:00Z"): break
        sim.step(*b)
        for o in sim.pool:
            if any(abs(o.H - h) < .2 and abs(o.L - l) < .2 for h, l in W) and id(o) not in seen:
                seen.add(id(o)); print("  박스", f(b[0]), f"{o.top:.1f}-{o.bot:.1f} lvl{o.lvl} fast {o.fast}")
        if b[0] in CHK:
            s = sim.snapshot()
            print("  ", CHK[b[0]], [(f"{c['top']:.1f}-{c['bot']:.1f}", "S" if c['dir'] < 0 else "L", f"f{c['fills']}", f"m{c['mode']}", c['H'], c['L']) for c in s["shown"]])
