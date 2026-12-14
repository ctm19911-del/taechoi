"""D20 (15:53 fast 46592-46625) formal score: minLegSecK comparison on the candidate bundle; shows D20-D22 rows."""
import sys, json, os; sys.path.insert(0, "/home/user/cuong/sim")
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
    for r in res:
        if r["id"] in os.environ.get("ROWS", "D12,D20,D21,D22").split(","): print("    ", r["id"], "O" if r["all"] else "x", r["got"], "| want", r["want"], flush=True)
