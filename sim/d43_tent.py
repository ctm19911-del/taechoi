"""cascade 15행 구성(fast 켬) + 잠정 극점(cascTent, 작은 파동 3봉). B1 B5 B9 B10 확인 + 전체 채점."""
import sys, io, contextlib; sys.path.insert(0, "/home/user/cuong/sim")
from multiprocessing import Pool
from d42_cgreedy import CB
F = {**CB, "killThru": 1, "useRange": True, "rangeAuto": True, "tpWave": 0}
V = {"F(15행)": F, "F+잠정극점": {**F, "cascTent": True}}
def run(n):
    from score import evaluate
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): s, res, aux = evaluate(V[n], verbose=True)
    return n, sorted(r["id"] for r in res if r["all"]), [l for l in buf.getvalue().splitlines() if l.split(" ")[0] in ("B1", "B5", "B9", "B10", "B3", "B6")]
if __name__ == "__main__":
    with Pool(2) as p:
        out = p.map(run, list(V))
    base = set(out[0][1])
    for n, ok, ls in out:
        g = {k: sum(1 for x in ok if x[0] == k) for k in "BACD"}
        print(f"{n}: B{g['B']} A{g['A']} C{g['C']} D{g['D']} (계 {len(ok)}) +{sorted(set(ok) - base)} -{sorted(base - set(ok))}")
        print("\n".join("   " + l for l in ls))
