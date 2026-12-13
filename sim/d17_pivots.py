"""Which zigzag level (S/M/L/X, BEST incl. zzBase 3) has each wave point as a confirmed pivot, and when it was confirmed."""
import sys, os, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST
from score import read
from cuong import Sim, load, ms, iso, TF_MIN
W = {"D5": (1, 47137.6, 46257.4), "D6": (1, 46689.4, 46321.0), "D7": (-1, 47200.0, 46176.8),
     "D12": (-1, 46360.5, 46108.1), "D14": (-1, 47000.0, 45620.9), "D15": (1, 46992.2, 46321.0)}
cfg = {**BEST, **json.loads(os.environ.get("XCFG", "{}"))}
start = ms(sys.argv[1]) if len(sys.argv) > 1 else ms("2026-12-10T00:00:00Z")
T = ms("2026-12-11T16:13:00Z")
sim = Sim(cfg, TF_MIN["15s"])
piv = {k: [] for k in range(4)}
prev = [(None, None)] * 4
for b in load("15s"):
    if b[0] < start: continue
    if b[0] >= T: break
    sim.step(*b)
    for k, lg in enumerate(sim.legs):
        cur = (lg.lastHb, lg.lastLb)
        if cur[0] != prev[k][0] and lg.lastHb is not None: piv[k].append(("H", lg.lastH, sim.ts[lg.lastHb], b[0]))
        if cur[1] != prev[k][1] and lg.lastLb is not None: piv[k].append(("L", lg.lastL, sim.ts[lg.lastLb], b[0]))
        prev[k] = cur
names = "SMLX"
for sid, (d, H, L) in W.items():
    print(f"== {sid} H{H} L{L}")
    for k in range(4):
        hit = [p for p in piv[k] if (p[0] == "H" and abs(p[1] - H) < 0.05) or (p[0] == "L" and abs(p[1] - L) < 0.05)]
        print(f"   {names[k]}: " + (", ".join(f"{p[0]}{p[1]} @{iso(p[2])[6:]} 확정 {iso(p[3])[6:]}" for p in hit) or "-"))
if os.environ.get("DUMP"):
    lo, hi = ms(os.environ["DUMP"].split(",")[0]), ms(os.environ["DUMP"].split(",")[1])
    for k in range(4):
        print(names[k], " ".join(f"{p[0]}{p[1]:.0f}@{iso(p[2])[9:]}" for p in piv[k] if lo <= p[2] <= hi))
