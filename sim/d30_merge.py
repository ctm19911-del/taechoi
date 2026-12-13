"""useMerge with rebound-depth (mergeRet) / extension (mergeExt) conditions — full score on EXP base (no extTier)."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP; from score import evaluate
base = {k: v for k, v in EXP.items() if k != "extTier"}
prev = None
for x in [json.loads(a) for a in sys.argv[1:]] or ({}, {"useMerge": True}, {"useMerge": True, "mergeRet": 0.382}, {"useMerge": True, "mergeExt": 0.2},
          {"useMerge": True, "mergeExt": 0.3}, {"useMerge": True, "mergeExt": 0.45}):
    s, res, aux = evaluate({**base, **x})
    g = {}
    for r in res: g.setdefault(r["id"][0], []).append(r)
    ok = {r["id"] for r in res if r["all"]}
    diff = "" if prev is None else f" +{sorted(ok - prev)} -{sorted(prev - ok)}"
    if prev is None: prev = ok
    print("EXP", json.dumps(x), {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()}, diff, flush=True)
