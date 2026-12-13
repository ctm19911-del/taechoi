"""zzBase (zigzag on base-bar closes) x lvl2 reversal %: D18 born-after-spike, then A2/A14/A28/D9/D18/D19 and D rows."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST; from score import evaluate
FOCUS = ["A2", "A14", "A28", "D9", "D18", "D19"]
cands = [json.loads(a) for a in sys.argv[1:]] or [{}]
for x in cands:
    cfg = {**BEST, "ovlFast": True, "zzDevX": 3.0, **x}
    s, res, aux = evaluate(cfg)
    g = {}
    for r in res: g.setdefault(r["id"][0], []).append(r)
    mn = [r for r in res if not r["tf"].endswith("s") and r["id"][0] in "BA"]
    print(json.dumps(x), {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()}, "B/A분봉", f"{sum(r['all'] for r in mn)}/{len(mn)}", flush=True)
    for r in res:
        if r["id"] in FOCUS or (r["id"][0] in "AD" and r["all"]):
            print(f"   {r['id']:4} {r['tf']:>4} {'OK' if r['all'] else '--'} want {r['want']:24} got {r['got']}")
