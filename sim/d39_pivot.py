"""쿠엉 v0.9.8 설정창(12-05): 파동 엔진 = 차트 TF 피벗 좌우 18봉. BEST(% 지그재그)와 전체 B/A/C/D 비교.
PIV = BEST + useZigzag False, autoLen False, zzBase 0, lenM 18 (한 레벨만), lenS 5 (TP1 5봉 피벗용, 그리지 않음), L/XL 끔."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST; from score import evaluate
PIV = {**BEST, "useZigzag": False, "autoLen": False, "zzBase": 0, "lenSi": 5, "lenMi": 18, "lenLi": 10**7, "useXL": False}
CFGS = {
    "BEST(%지그재그)": BEST,
    "PIV18": PIV,
    "PIV18+TP1 5봉": {**PIV, "tpWave": 1},
    "PIV18+TP1 5봉+로스≥0.25(진입제외)": {**PIV, "tpWave": 1, "minLoss": 0.25, "minLossMode": 1},
    "PIV18+TP1 5봉+로스≥0.25(안그림)": {**PIV, "tpWave": 1, "minLoss": 0.25, "minLossMode": 2},
    "BEST+로스≥0.25(진입제외)": {**BEST, "minLoss": 0.25, "minLossMode": 1},
}
only = sys.argv[1:] 
base = None
for name, cfg in CFGS.items():
    if only and name not in only: continue
    s, res, aux = evaluate(cfg)
    g = {}
    for r in res: g.setdefault(r["id"][0], []).append(r)
    ok = {r["id"] for r in res if r["all"]}
    if base is None: base = ok
    print(name, {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()}, f"+{sorted(ok - base)} -{sorted(base - ok)}", flush=True)
