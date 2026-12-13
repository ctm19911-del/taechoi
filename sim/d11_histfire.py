"""histFire check with FULL history: bars before the chart load time (loads.csv) are history.
Load time scanned at 3 points of the inferred interval; O = all match."""
import sys, csv, os, json
sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, judge
from score import read, parse_tf, symbol_of, snapshots
from cuong import ms, TF_MIN
rows = {r["id"]: r for r in read("samples.csv")}
loads = list(csv.DictReader(open("/home/user/cuong/sim/loads.csv")))
EXP = {**BEST, "ovlFast": True, "zzDevX": 3.0}
extra = {"C16": "2026-12-06T16:00:00Z"}  # alt: C16 = same live pane as C12 (identical texts)
for cn, cfg in (("BEST", BEST), ("EXP", EXP)):
    for hf in [int(x) for x in os.environ.get('HF','0,1,2').split(',')]:
        res = []
        for L in loads:
            lo, hi = ms(L["load_lo"]), ms(L["load_hi"])
            lts = [lo + 1000, (lo + hi) // 2, hi]
            for sid in L["samples"].split(";"):
                r = rows.get(sid)
                if not r or r["fills"] == "" or symbol_of(r) is None: continue
                tf = L["tf"]; T = ms(r["screen_utc"])
                ch = [judge(r, snapshots({**cfg, "histFire": hf, "loadT": lt}, tf, [T], None, L["sym"])[T]) for lt in lts]
                v = "O" if all(c == "O" for c in ch) else "~" if "O" in ch else "x"
                res.append((sid, v, "".join(ch)))
        r = rows["C16"]; T = ms(r["screen_utc"])
        alt = judge(r, snapshots({**cfg, "histFire": hf, "loadT": ms(extra["C16"])}, "30s", [T], None)[T])
        print(f"{cn} hf{hf}: O {sum(v=='O' for _,v,_ in res)}/{len(res)} ~{sum(v=='~' for _,v,_ in res)} | " + " ".join(f"{s}:{c}" for s, v, c in res if v != "x") + f" | C16(16:00 로드):{alt}", flush=True)
