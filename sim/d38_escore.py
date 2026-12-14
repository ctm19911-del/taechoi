"""E batch (held-out replays, 12-05 and earlier): score only — no rule fitting. BEST / EXP / EXP+bundle / EXP+bundle+regenHL 1.
Rows marked as old-indicator screens (notes contain '구버전') are reported separately. Seconds TFs need data/BTCUSDT_{1s,10s,15s,30s}.csv covering the date
(currently 12-03~); older dates need aggTrades from data.binance.vision first."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, EXP; from score import evaluate, read
BUNDLE = {"zzBaseRaw": 2, "zzBaseRawTf": 0.25, "zzRetM": 0.618, "zzRetOr": True, "zzRetMin": 0.435, "minLegSecK": 0.56}
CFGS = {"BEST": BEST, "EXP": EXP, "EXP+묶음": {**EXP, **BUNDLE}, "EXP+묶음+regenHL1": {**EXP, **BUNDLE, "regenHL": 1}}
old = {r["id"] for r in read("samples.csv") if r["id"].startswith("E") and "구버전" in r["notes"]}
for name, cfg in CFGS.items():
    s, res, aux = evaluate(cfg)
    g = {}
    for r in res: g.setdefault(r["id"][0], []).append(r)
    E = g.get("E", [])
    cur = [r for r in E if r["id"] not in old]; ol = [r for r in E if r["id"] in old]
    print(name, {k: f"{sum(r['all'] for r in v)}/{len(v)}" for k, v in g.items()},
          f"| E 현행 {sum(r['all'] for r in cur)}/{len(cur)}, E 구버전 {sum(r['all'] for r in ol)}/{len(ol)}", flush=True)
    for r in E:
        print(f"    {r['id']:4} {r['tf']:>3} {'O' if r['all'] else 'x'} p{int(r['price'])}f{int(r['fills'])}m{int(r['mode'])}{' 구버전' if r['id'] in old else ''} | got {r['got']} | want {r['want']}", flush=True)
