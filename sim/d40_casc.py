"""쿠엉 12-08 패널 구조 시험: 차트 TF 피벗 10봉 → 피벗들로 큰 파동 최대 K단계(cascade). BEST(% 지그재그)와 B/A/C/D 비교.
인자: 설정 이름(없으면 전부). results/cascade*.txt"""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, EXP; from score import evaluate
BUNDLE = {"zzBaseRaw": 2, "zzBaseRawTf": 0.25, "zzRetM": 0.618, "zzRetOr": True, "zzRetMin": 0.435, "minLegSecK": 0.56}
C = {**BEST, "cascade": 5, "cascN": 10, "cascS": 3, "cascM": 1, "zzBase": 0, "tpWave": 1}
CFGS = {
    "BEST": BEST, "EXP+묶음": {**EXP, **BUNDLE},
    "C5m1": C, "C4m1": {**C, "cascade": 4}, "C5m2": {**C, "cascM": 2},
    "C5m1-min2": {**C, "cascMin": 2}, "C5m1-tp0": {**C, "tpWave": 0},
}
sel = sys.argv[1:] or list(CFGS)
for name in sel:
    s, res, aux = evaluate(CFGS[name])
    g = {}
    for r in res: g.setdefault(r["id"][0], []).append(r)
    ok = sorted(r["id"] for r in res if r["all"])
    print(name, {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()}, ok, flush=True)
