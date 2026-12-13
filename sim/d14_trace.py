"""For each 15s D row: the wave found by d13_pairs. Scan chart-history starts; does our model (BEST) ever draw that box,
and what is its state at screen time?  Output: start -> born/armed/fills/end, and what the model shows instead."""
import sys, json, os; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, EXP, judge
from score import read, snapshots
from cuong import run_screen, ms, iso
W = {"D5": (1, False, 47137.6, 46257.4), "D6": (1, True, 46689.4, 46321.0), "D7": (-1, False, 47200.0, 46176.8),
     "D12": (-1, False, 46360.5, 46108.1), "D14": (-1, True, 47000.0, 45620.9), "D15": (1, True, 46992.2, 46321.0)}
cfg = {**BEST, **json.loads(os.environ.get("XCFG", "{}"))}
rows = {r["id"]: r for r in read("/home/user/cuong/samples.csv")}
ids = sys.argv[1].split(",")
starts = sys.argv[2].split(",")
for sid in ids:
    r = rows[sid]; T = ms(r["screen_utc"]); d, fast, H, L = W[sid]
    print(f"== {sid} want {r['dir']} {r['top']}-{r['bottom']} f{r['fills']} {r['shown']}  wave H{H} L{L} {'fast' if fast else 'normal'}", flush=True)
    for s in starts:
        st = ms(s)
        sim = snapshots(cfg, "15s", [T], st, "BTCUSDT")[T]
        m = [b for b in sim.boxes if b.dir == d and abs(b.H - H) < 0.6 and abs(b.L - L) < 0.6 and b.fast == fast]
        j = judge(r, sim)
        sh = sim.snapshot()
        mainS = ", ".join(f"{'L' if c['dir']==1 else 'S'}{c['top']:.0f}-{c['bot']:.0f} f{c['fills']} m{c['mode']}" for c in sh['shown'])
        desc = "; ".join(f"lvl{b.lvl} born {iso(b.born)} arm{int(b.armed)} f{b.fills} {'done '+b.endTxt+' '+str(iso(b.endT)) if b.done else 'live'}" for b in m) or "박스 없음"
        print(f"  start {s[5:16]} {j} | {desc} || 표시: {mainS} pos{sim.posSt}", flush=True)
