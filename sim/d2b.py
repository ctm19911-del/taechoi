import sys, csv, json
sys.path.insert(0, "/home/user/cuong/sim")
from cuong import Sim, Z, DEFAULTS, iso
cfg = {**DEFAULTS, **Z, **json.loads(sys.argv[1] if len(sys.argv) > 1 else "{}")}
bars = [(int(r["t"]), float(r["o"]), float(r["h"]), float(r["l"]), float(r["c"])) for r in csv.DictReader(open("/home/user/cuong/data/BTCUSDT_1h_tv1211.csv"))]
s = Sim(cfg, 60)
for b in bars: s.step(*b)
print("at", iso(s.t))
for b in s.live(): print(" ", b.dir, "lvl", b.lvl, "F" if b.fast else " ", f"{b.top:.1f}-{b.bot:.1f} SL {b.sl0:.1f}", "H", b.H, "L", b.L, "f", b.fills, iso(b.born))
sn = s.snapshot()
for d in ("long", "short"):
    o = sn[d]; print(d, None if not o else f"{o['top']:.1f}-{o['bot']:.1f} f{o['fills']} m{o['mode']} k{o['kind']} H{o['H']}/L{o['L']}")
