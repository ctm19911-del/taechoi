"""cascade 계열: 단계 엔진(피벗 10, 작은 파동 3, 단계 5) 위에서 표시·수명 토글을 하나씩 켜며 채점(전진 선택).
매 라운드 후보를 하나씩 더해 전체 맞은 행 수가 가장 많이 느는 것 채택(잃는 행 함께 기록). 늘지 않으면 끝."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from multiprocessing import Pool
from cuong import DEFAULTS, Z
CB = {**DEFAULTS, **Z, "cascade": 5, "cascN": 10, "cascS": 3, "cascM": 1, "tpWave": 1, "minLoss": 0.25, "zzBase": 0}
CANDS = {
    "pickLvl": {"pickLvl": True}, "pickNormFirst": {"pickNormFirst": True},
    "onePos": {"onePos": True}, "useArm": {"useArm": True, "armK": 0.0},
    "killThru1": {"killThru": 1}, "killThru1+revive2": {"killThru": 1, "revivePiv": 2},
    "range(auto)": {"useRange": True, "rangeAuto": True}, "ovlNoFill": {"ovlNoFill": True},
    "minLegK0.3": {"minLegK": 0.3}, "sameEndBig": {"sameEndBig": True}, "tpWave0": {"tpWave": 0},
    "showFast off": {"showFast": False},
}
def run(cfg):
    from score import evaluate
    s, res, aux = evaluate(cfg)
    return sorted(r["id"] for r in res if r["all"])
def fmt(ok):
    g = {k: sum(1 for x in ok if x[0] == k) for k in "BACD"}
    return f"B{g['B']} A{g['A']} C{g['C']} D{g['D']} (계 {len(ok)})"
if __name__ == "__main__":
    cur, chosen = dict(CB), []
    with Pool(4) as pool:
        base = set(pool.apply(run, (cur,)))
        print("기본(단계5만)", fmt(base), sorted(base), flush=True)
        left = dict(CANDS)
        while left:
            names = list(left)
            outs = pool.map(run, [{**cur, **left[n]} for n in names])
            best = None
            for n, ok in zip(names, outs):
                ok = set(ok)
                print(f"  +{n:18} {fmt(ok)}  +{sorted(ok - base)} -{sorted(base - ok)}", flush=True)
                if best is None or len(ok) > len(best[1]): best = (n, ok)
            if len(best[1]) <= len(base):
                print("더 늘지 않음 → 끝", flush=True); break
            n, ok = best
            print(f"채택 {n}: {fmt(ok)}  +{sorted(ok - base)} -{sorted(base - ok)}", flush=True)
            cur.update(left.pop(n)); chosen.append(n); base = ok
            if n == "killThru1+revive2": left.pop("killThru1", None)
            if n == "killThru1": left.pop("killThru1+revive2", None); left["revive2"] = {"revivePiv": 2}
        print("최종 채택:", chosen, fmt(base), flush=True)
        print("CFG", json.dumps({k: v for k, v in cur.items() if DEFAULTS.get(k, None) != v}, ensure_ascii=False), flush=True)
