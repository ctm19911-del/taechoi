"""histFire 4 (fireDev % from the extreme since fill, judged at 3m closes -> 3/3 불타기) — full score, BEST and EXP."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST; from score import evaluate
for name, base in (("BEST", BEST), ("EXP", {**BEST, "ovlFast": True, "zzDevX": 3.0})):
    prev = None
    for x in [json.loads(a) for a in sys.argv[1:]] or ({}, {"histFire": 4}, {"histFire": 4, "fireDev": 1.0}, {"histFire": 4, "fireDev": 2.0}):
        s, res, aux = evaluate({**base, **x})
        g = {}
        for r in res: g.setdefault(r["id"][0], []).append(r)
        mn = [r for r in res if not r["tf"].endswith("s") and r["id"][0] in "BA"]
        ok = {r["id"] for r in res if r["all"]}
        diff = "" if prev is None else f" +{sorted(ok - prev)} -{sorted(prev - ok)}"
        if prev is None: prev = ok
        print(name, json.dumps(x), {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()}, "B/A분봉", f"{sum(r['all'] for r in mn)}/{len(mn)}", diff, flush=True)
