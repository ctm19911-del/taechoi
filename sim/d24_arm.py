"""Arming variants on the 'box born with price already inside' rows + D9 (EXP + extTier)."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP, judge
from score import read, parse_tf, symbol_of, snapshots
from cuong import ms
rows = {r["id"]: r for r in read("/home/user/cuong/samples.csv")}
ids = ["A2", "A14", "A28", "D18", "D19", "D9"]
for x in [json.loads(a) for a in sys.argv[1:]]:
    out = []
    for sid in ids:
        r = rows[sid]; tf, _ = parse_tf(r["tf"]); sym = symbol_of(r); T = ms(r["screen_utc"])
        st = ms("2026-12-10T12:00:00Z") if sid.startswith("D") else None
        sim = snapshots({**EXP, "extTier": 1, **x}, tf, [T], st, sym)[T]
        ext = [b for b in sim.boxes if getattr(b, "ext", False) and not b.done]
        o = sim.snapshot(); d = 1 if r["dir"] == "long" else -1
        cand = [c for c in o["shown"] if c["dir"] == d]
        out.append(f"{sid}:{judge(r, sim)}(want f{r['fills']}; {','.join(str(c['fills'])+'@'+str(round(c['top'])) for c in cand)}{' ext'+str([(round(b.top),b.fills,b.armed) for b in ext]) if sid=='D9' else ''})")
    print(json.dumps(x), " ".join(out), flush=True)
