"""12-03 E 후속: SL 여유 0.01R(BEST), promote, redrawEnd — B/A/C/D/E 전체 채점. results/promote.txt"""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from multiprocessing import Pool
from startexp import BEST, EXP
V = {"BEST": BEST, "BEST slBuf1.0": {**BEST, "slBuf": 1.0}, "EXP": EXP, "EXP slBuf1.0": {**EXP, "slBuf": 1.0},
     "EXP+promote": {**EXP, "promote": True}, "EXP+redrawEnd1": {**EXP, "redrawEnd": 1}, "EXP+redrawEnd2": {**EXP, "redrawEnd": 2}}
def run(n):
    from score import evaluate
    s, res, aux = evaluate(V[n])
    return n, sorted(r["id"] for r in res if r["all"]), {a["id"] for a in aux if a["ok"]}
if __name__ == "__main__":
    with Pool(4) as p:
        out = dict((n, (ok, ax)) for n, ok, ax in p.map(run, list(V)))
    for n, (ok, ax) in out.items():
        base = set(out["BEST" if n.startswith("BEST") else "EXP"][0])
        g = {k: sum(1 for x in ok if x[0] == k) for k in "BACDE"}
        print(f"{n:16} B{g['B']} A{g['A']} C{g['C']} D{g['D']} E{g['E']} (계 {len(ok)}) aux {len(ax)} | +{sorted(set(ok) - base)} -{sorted(base - set(ok))}", flush=True)
