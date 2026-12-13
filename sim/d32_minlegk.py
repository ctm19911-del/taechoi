"""Seconds-chart minimum wave = minLeg × tf^k — full score on EXP."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP; from score import evaluate
prev = None
for x in [json.loads(a) for a in sys.argv[1:]]:
    s, res, aux = evaluate({**EXP, **x})
    g = {}
    for r in res: g.setdefault(r["id"][0], []).append(r)
    ok = {r["id"] for r in res if r["all"]}
    diff = "" if prev is None else f" +{sorted(ok - prev)} -{sorted(prev - ok)}"
    if prev is None: prev = ok
    print("EXP", json.dumps(x), {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()}, diff, flush=True)
