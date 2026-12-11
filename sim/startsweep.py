import sys
sys.path.insert(0, "/home/user/cuong/sim"); sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, judge
from score import read, parse_tf, symbol_of, snapshots
from cuong import TF_MIN, ms, load, iso
ids = sys.argv[1].split(","); stepH = float(sys.argv[2]); sinceH = float(sys.argv[3])
rows = {r["id"]: r for r in read("samples.csv")}
for i in ids:
    r = rows[i]; tf, _ = parse_tf(r["tf"]); sym = symbol_of(r); T = ms(r["screen_utc"])
    first = load(tf, sym)[0][0]; st = max(first, T - int(sinceH * 3600e3)); res = []
    while st < T - 3600e3 * 2:
        res.append((iso(st), judge(r, snapshots(BEST, tf, [T], int(st), sym)[T]))); st += int(stepH * 3600e3)
    print(i, tf, "want f" + r["fills"], " ".join(f"{a[3:5]}d{a[6:8]}{b}" for a, b in res) if stepH < 24 else res, flush=True)
