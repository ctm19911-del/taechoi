"""BEST failing rows: price/fills/mode flags + our shown boxes and open position at screen time (for triage)."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, EXP
import score
from score import evaluate, read
cfg = EXP if len(sys.argv) > 1 and sys.argv[1] == "EXP" else BEST
s, res, aux = evaluate(cfg)
rows = {r["id"]: r for r in read("/home/user/cuong/samples.csv")}
for r in res:
    if r["all"]: continue
    w = rows[r["id"]]
    print(f"{r['id']:4} {r['tf']:>3} {w['dir']:5} want {w['top']}-{w['bottom']} f{w['fills']} {w['shown']:4} | price {int(r['price'])} fills {int(r['fills'])} mode {int(r['mode'])}")
print("통과:", " ".join(r["id"] for r in res if r["all"]))
