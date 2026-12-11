"""Reference only (30s, no server check): left edge of A2/A30/A9 box 50569-50518 vs the lower highs named in samples."""
import json, sys
from score import snapshots
from cuong import Z, DEFAULTS, ms, iso, load
from score_min import run
BEST = {**DEFAULTS, **Z, "onePos": True, "useArm": True, "armK": 0.0, "zzDevL": 1.5, "zzDevX": 2.0,
        "fastTop": 1.1227, "killThru": 1, "revivePiv": 2, "useRange": True, "rangeAuto": True}
cfg = {**BEST, **(json.loads(sys.argv[1]) if len(sys.argv) > 1 else {})}
bars = {b[0]: b for b in load("30s")}
ts = [ms(x) for x in ("2026-12-09T16:53:40", "2026-12-09T17:06:40", "2026-12-09T17:10:40")]
for t, sim in snapshots(cfg, "30s", ts).items():
    hit = [o for o in sim.live() if o.dir == 1 and abs(o.top - 50569) < 3]
    print(iso(t), [(iso(o.born), bars.get(o.born, (0, 0, 0))[2], o.fills) for o in hit] or "box not live")
