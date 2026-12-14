"""E batch (held-out replays, 12-05 and earlier): score only — no rule fitting. BEST / EXP / EXP+bundle / EXP+bundle+regenHL 1.
Rows marked as old-indicator screens (notes contain '구버전') are reported separately. Seconds TFs need data/BTCUSDT_{1s,10s,15s,30s}.csv covering the date
(currently 12-03~); older dates need aggTrades from data.binance.vision first."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, EXP; from score import evaluate, read
BUNDLE = {"zzBaseRaw": 2, "zzBaseRawTf": 0.25, "zzRetM": 0.618, "zzRetOr": True, "zzRetMin": 0.435, "minLegSecK": 0.56}
V098 = {**BEST, "useZigzag": False, "autoLen": False, "zzBase": 0, "lenSi": 5, "lenMi": 18, "lenLi": 10**7, "useXL": False, "tpWave": 1}  # v0.9.8 설정창: 피벗 18 / 작은 파동 5 (minLoss 0.25는 BEST에 있음)
from d43_tent import F as CF  # cascade 15행 구성(CB + killThru 1 + range auto + tpWave 0, fast 켬)
CFGS = {"cascade①(10/3/단계5)": {**CF, "cascade": 5}, "cascade②(10/3/단계없음)": {**CF, "cascade": -1}, "v0.9.8(18/5)": V098, "BEST": BEST, "EXP": EXP, "EXP+묶음": {**EXP, **BUNDLE}, "EXP+묶음+regenHL1": {**EXP, **BUNDLE, "regenHL": 1}}
old = {r["id"] for r in read("samples.csv") if r["id"].startswith("E") and "구버전" in r["notes"]}
def run(name):
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): s, res, aux = evaluate(CFGS[name], verbose=True)
    lines = {l.split(" ")[0]: l for l in buf.getvalue().splitlines()}
    return name, res, lines
if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(4) as p:
        outs = p.map(run, list(CFGS))
    for name, res, lines in outs:
        g = {}
        for r in res: g.setdefault(r["id"][0], []).append(r)
        E = g.get("E", [])
        cur = [r for r in E if r["id"] not in old]; ol = [r for r in E if r["id"] in old]
        print(name, {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()},
              f"| E 현행 {sum(r['all'] for r in cur)}/{len(cur)}, E 구버전 {sum(r['all'] for r in ol)}/{len(ol)}", flush=True)
        for r in E:
            print("    " + lines.get(r["id"], r["id"]) + (" [구버전]" if r["id"] in old else ""), flush=True)
