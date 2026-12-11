import sys
sys.path.insert(0, "/home/user/cuong/sim")
from cuong import Sim, load, Z, DEFAULTS, TF_MIN, iso, ms
import json
cfg = {**DEFAULTS, **Z, **json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}")}
tf = sys.argv[1]
s = Sim(cfg, TF_MIN[tf])
print("lens", s.lenS, s.lenM, s.lenL, s.lenX)
orig = Sim.f_onLeg
def spy(self, lvl, nl, H, L, Hb, Lb, rawH, rawL):
    if nl and self.t >= ms("2026-12-08T00:00:00Z"):
        print(iso(self.t), "lvl", lvl, "dir", nl, "H", H, iso(self.ts[Hb]) if Hb is not None else "", "L", L, iso(self.ts[Lb]) if Lb is not None else "")
    return orig(self, lvl, nl, H, L, Hb, Lb, rawH, rawL)
Sim.f_onLeg = spy
for b in load(tf): s.step(*b)
print("live:")
for b in s.live():
    print(" ", b.dir, "lvl", b.lvl, "F" if b.fast else "", f"{b.top:.1f}-{b.bot:.1f}", "H", b.H, "L", b.L, "f", b.fills, iso(b.born))
for i, lg in enumerate(s.legs): print("leg", i, "zzDir", lg.zzDir, "zzH", lg.zzH, "zzL", lg.zzL, "lastH", lg.lastH, "lastL", lg.lastL)
