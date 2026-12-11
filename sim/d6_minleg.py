"""Minimum wave size by TF: does 1h drop the small wave 47137.6/46176.8 (2.04%) box while 5m keeps it, with B3/B·A held."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST; from score import snapshots; from score_min import run; from cuong import ms
T = ms("2026-12-11T14:09:07Z"); T3 = ms("2026-12-11T14:15:22Z")
cands = [{}] + [{"minLegK": k} for k in (0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5)] + [{"minLeg60": v} for v in (2.2, 3.0, 5.0)]
if len(sys.argv) > 1: cands = [json.loads(a) for a in sys.argv[1:]]
for x in cands:
    cfg = {**BEST, "ovlFast": True, "zzDevX": 3.0, **x}
    r = run(cfg); o = [f"{json.dumps(x):22} BA {r['rows']} {sum(map(int, r['rows']))}/20 B3 {'OK' if r['rows'][2]=='1' else '--'}"]
    for tf, t in [("60", T), ("5", T), ("3", T3)]:
        s = snapshots(cfg, tf, [t], None, "BTCX")[t]; sn = s.snapshot(); L = sn["long"]
        small = [b for b in s.live() if b.dir == 1 and abs(b.H - 47137.6) < .5 and abs(b.L - 46176.8) < .5]
        o.append(f"{tf}m main {L['top']:.0f} f{L['fills']} m{L['mode']}" + (" F" if L.get('fast') else "") + f" small:{len(small)}" if L else f"{tf}m -")
    print(" | ".join(o), flush=True)
