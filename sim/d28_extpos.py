"""extNeedPos: ext box only when the parent fast box held a position before its stop bar. Full score on EXP base."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, EXP; from score import evaluate
base = {k: v for k, v in EXP.items() if k != "extTier"}
prev = None
for x in ({}, {"extTier": 1}, {"extTier": 1, "extNeedPos": True}):
    s, res, aux = evaluate({**base, **x})
    g = {}
    for r in res: g.setdefault(r["id"][0], []).append(r)
    ok = {r["id"] for r in res if r["all"]}
    diff = "" if prev is None else f" +{sorted(ok - prev)} -{sorted(prev - ok)}"
    if prev is None: prev = ok
    print("EXP", json.dumps(x), {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()}, diff, flush=True)
    for r in res:
        if r["id"] in ("A13", "D9", "D14", "D15", "D16", "D17"):
            print("   ", r["id"], {k: v for k, v in r.items() if k not in ("id",)}, flush=True)
