"""useMerge: for helped/broken rows, the merge events behind the box we show, with rebound depth as a fraction of the prior wave R."""
import sys, os, json; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP
from score import read, parse_tf, symbol_of, snapshots
from cuong import Sim, ms
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t/1000, timezone.utc).strftime('%m-%d %H:%M')
_init = Sim.__init__
def init(self, *a, **k): _init(self, *a, **k); self.mergeLog = []
Sim.__init__ = init
base = {k: v for k, v in EXP.items() if k != "extTier"}
ROWS = sys.argv[1].split(",")
for r in read("samples.csv"):
    if r["id"] not in ROWS: continue
    tf, _ = parse_tf(r["tf"]); sym = symbol_of(r); T = ms(r["screen_utc"])
    for tag, cfg in (("off", base), ("merge", {**base, "useMerge": True, **json.loads(os.environ.get("MX", "{}"))})):
        sim = snapshots(cfg, tf, [T], None, sym)[T]
        snap = sim.snapshot(); o = snap[r["dir"]]
        got = f"{o['top']:.1f}-{o['bot']:.1f} f{o['fills']} m{o['mode']} H{o['H']}/L{o['L']}" if o else "-"
        print(f"{r['id']:4} {tf:>3} {tag:5} want {r['top']}-{r['bottom']} f{r['fills']} {r['shown']} | got {got}")
        if tag == "merge":
            live = {(b.H, b.L) for b in sim.live()}
            for (t, lv, d, mH, mL, reb, oth, ret) in sim.mergeLog:
                if o and ((d == -1 and mH == o["H"] and mL == o["L"]) or (d == 1 and mH == o["H"] and mL == o["L"])) or (mH, mL) in live:
                    print(f"      merge {f(t)} lvl{lv} dir{d:+d} 합친파동 {mH}/{mL} 반등 {reb} (앞 끝 {oth}) ret {ret:.3f} ext {((oth - mL) if d == -1 else (mH - oth)) / max((mH - oth) if d == -1 else (oth - mL), 1e-9):.3f}" + ("  ← 표시 박스" if o and mH == o['H'] and mL == o['L'] else ""))
