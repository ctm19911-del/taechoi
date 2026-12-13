"""C12/C16 TP1: trace our short box 47108-46950 (30s) — level, wave, tp1 over time, and every level's last pivots."""
import sys, os, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP
from cuong import Sim, load, ms, TF_MIN
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%H:%M:%S')
cfg = {**EXP, **json.loads(os.environ.get("XCFG", "{}"))}
start = ms(os.environ.get("START", "2026-12-06T00:00:00Z"))
sim = Sim(cfg, TF_MIN["30s"]); last = None
for b in load("30s"):
    if b[0] < start: continue
    if b[0] > ms("2026-12-06T16:45:00Z"): break
    sim.step(*b)
    bx = [o for o in sim.boxes if o.dir == -1 and abs(o.top - 47108) < 5 and abs(o.bot - 46950) < 5]
    for o in bx:
        st = (o.lvl, o.fast, round(o.H, 1), round(o.L, 1), round(o.tp1, 1), o.fills, o.tp1Hit, o.done)
        if st != last:
            lg = sim.legs[o.lvl]
            print(f(b[0]), "박스 lvl", o.lvl, "H", round(o.H, 1), "L", o.L, "tp1", round(o.tp1, 1), "fills", o.fills, "tp1Hit", o.tp1Hit, "done", o.done,
                  "| 레벨 마지막 피벗 H", lg.lastH, f(sim.ts[lg.lastHb]) if lg.lastHb is not None else None, "L", lg.lastL, f(sim.ts[lg.lastLb]) if lg.lastLb is not None else None)
            last = st
print("16:40 각 레벨 마지막 피벗:")
for k, lg in enumerate(sim.legs):
    print("  ", "SMLX"[k], "H", lg.lastH, f(sim.ts[lg.lastHb]) if lg.lastHb is not None else None, "L", lg.lastL, f(sim.ts[lg.lastLb]) if lg.lastLb is not None else None, "dev", )
