"""lhWaves(낮아지는 고점마다 파동) 채점: EXP 기준, 제한 없음 / 최근 5 / 최근 3. results/lh.txt"""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from multiprocessing import Pool
from startexp import EXP
V = {"EXP": EXP, "EXP+lh10 전부": {**EXP, "lhWaves": 10}, "EXP+lh10 최근5": {**EXP, "lhWaves": 10, "lhMax": 5}, "EXP+lh10 최근3": {**EXP, "lhWaves": 10, "lhMax": 3}}
def run(n):
    from score import evaluate
    s, res, aux = evaluate(V[n])
    return n, sorted(r["id"] for r in res if r["all"]), sum(a["ok"] for a in aux)
if __name__ == "__main__":
    with Pool(4) as p:
        out = p.map(run, list(V))
    base = set(out[0][1])
    for n, ok, ax in out:
        g = {k: sum(1 for x in ok if x[0] == k) for k in "BACDE"}
        print(f"{n:16} B{g['B']} A{g['A']} C{g['C']} D{g['D']} E{g['E']} (계 {len(ok)}) aux {ax} | +{sorted(set(ok) - base)} -{sorted(base - set(ok))}", flush=True)
