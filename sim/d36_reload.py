"""D21/D22 reload pair (+ D16/D17 on the same loads): start = load time - N bars, sweep N; history on closed bars, zzBaseLive 2 = realtime after load."""
import sys, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP, judge
from score import read, snapshots
from cuong import ms
rows = {r["id"]: r for r in read("samples.csv")}
LOADS = {"16:22": (["D16", "D22"], ["2026-12-11T16:22:15Z", "2026-12-11T16:22:30Z"]),
         "16:31": (["D17", "D21"], ["2026-12-11T16:31:15Z", "2026-12-11T16:31:30Z"])}
B = {"zzBaseRaw": 2, "zzBaseRawTf": 0.25, "zzDevMSecK": 0.1, "minLegSecK": 0.5}
CFGS = {k: v for k, v in {"묶음+ret0.618": {**B, "zzRetM": 0.618}, "묶음+ret0.618+live2": {**B, "zzRetM": 0.618, "zzBaseLive": 2}}.items()}
for name, x in CFGS.items():
    print("==", name, flush=True)
    for ld, (ids, lts) in LOADS.items():
        res = {}
        for N in range(900, 1501, 15):
            for lt in lts:
                st = ms(lt) - N * 15000
                T = {s: ms(rows[s]["screen_utc"]) for s in ids}
                sn = snapshots({**EXP, **x, "loadT": ms(lt)}, "15s", list(T.values()), st, "BTCUSDT")
                res[(N, lt[11:19])] = "".join(judge(rows[s], sn[T[s]]) for s in ids)
        # compress runs of N with the same result
        line, prevv, start = [], None, None
        for (N, lt), v in sorted(res.items()):
            if v != prevv:
                if prevv is not None: line.append(f"{start}~{last}:{prevv}")
                prevv, start = v, f"{N}/{lt[3:]}"
            last = f"{N}/{lt[3:]}"
        line.append(f"{start}~{last}:{prevv}")
        print(f"  로드 {ld} {'+'.join(ids)}:", " ".join(line), flush=True)
