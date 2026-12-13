"""Fixed chart-history start (TV loads history once; zigzag initialises at the first loaded bar).
Score D rows of broadcast yps4BcXjwkE for a grid of start times."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, judge
from score import read, parse_tf, symbol_of, snapshots
from cuong import ms, iso
rows = [r for r in read("samples.csv") if r["broadcast"] == "yps4BcXjwkE" and r["fills"] != ""]
starts = [x for x in sys.argv[1].split(",")]
for r in rows:
    tf, _ = parse_tf(r["tf"]); T = ms(r["screen_utc"])
    out = []
    for s in starts:
        st = ms(s)
        out.append(" " if st >= T else judge(r, snapshots(BEST, tf, [T], st, "BTCUSDT")[T]))
    print(f"{r['id']:4} {tf:>3} {r['screen_utc'][11:16]} {r['dir']:5} want f{r['fills']} {''.join(out)}", flush=True)
