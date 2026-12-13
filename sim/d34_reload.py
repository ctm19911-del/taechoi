"""Reload emulation: history from start st computed on closed bars; after load time, realtime (zzBaseLive). Short boxes near 46990-47400 at the screen time."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP
from cuong import Sim, load, ms, TF_MIN
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t/1000, timezone.utc).strftime('%H:%M:%S')
X = {"zzBaseRaw": 2, "zzBaseRawTf": 0.25, "minLegSecK": 0.5, "zzDevMSec": 0.45}
bars = load("15s")
for scr, ld in (("16:23:00", "16:22:00"), ("16:35:00", "16:31:00")):
    out = {}
    for m in range(0, 61, 4):
        st = ms("2026-12-11T11:00:00Z") + m * 60000
        sim = Sim({**EXP, **X}, TF_MIN["15s"])
        for b in bars:
            if b[0] < st: continue
            if b[0] > ms(f"2026-12-11T{scr}Z"): break
            if b[0] >= ms(f"2026-12-11T{ld}Z"): sim.cfg["zzBaseLive"] = True
            sim.step(*b)
        s = sim.snapshot()
        sh = tuple((f"{c['top']:.1f}-{c['bot']:.1f}", "S" if c['dir'] < 0 else "L", f"f{c['fills']}", f"m{c['mode']}") for c in s["shown"])
        lv = tuple(f"{o.top:.1f}-{o.bot:.1f}{'f' if o.fast else ''}{'e' if getattr(o,'ext',False) else ''}" for o in sim.live() if o.dir == -1 and o.top > 46990)
        out.setdefault((sh, lv), []).append(f(st)[:5])
    print("화면", scr, "로드", ld)
    for (sh, lv), sts in out.items(): print("  시작", sts[0], "~", sts[-1], "\n    표시", sh, "\n    47000 위 숏(살아 있는)", lv)
