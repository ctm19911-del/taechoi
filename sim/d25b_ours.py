"""For BEST failing rows: what our model shows instead (same-direction shown box with its wave) and open position."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from collections import defaultdict
from startexp import BEST
from score import read, parse_tf, symbol_of, snapshots
from cuong import ms, iso
fails = [l.split()[0] for l in open("/home/user/cuong/results/fails_best.txt") if not l.startswith("통과")]
rows = {r["id"]: r for r in read("/home/user/cuong/samples.csv")}
grp = defaultdict(list)
for i in fails:
    r = rows[i]; tf, _ = parse_tf(r["tf"]); grp[(tf, symbol_of(r))].append(i)
for (tf, sym), ids in grp.items():
    sims = snapshots(BEST, tf, [ms(rows[i]["screen_utc"]) for i in ids], None, sym)
    for i in ids:
        r = rows[i]; sim = sims[ms(r["screen_utc"])]; d = 1 if r["dir"] == "long" else -1
        sh = sim.snapshot()["shown"]
        live = {b.drawId: b for b in sim.boxes}
        def desc(c):
            b = next((x for x in sim.boxes if not x.done and abs(x.top - c["top"]) < 0.01 and x.dir == c["dir"]), None)
            w = f" 파동 {b.H}/{b.L} lvl{b.lvl}{'f' if b.fast else ''}{'e' if getattr(b,'ext',False) else ''}" if b else ""
            return f"{'L' if c['dir']==1 else 'S'}{c['top']:.0f}-{c['bot']:.0f} f{c['fills']} m{c['mode']}{w}"
        pos = next((b for b in sim.boxes if b.drawId == sim.posSt[0] and not b.done), None)
        ps = f"포지션 {'L' if pos.dir==1 else 'S'}{pos.top:.0f}-{pos.bot:.0f} f{pos.fills} 파동 {pos.H}/{pos.L}" if pos else "포지션 없음"
        print(f"{i:4} {tf:>3} want {r['dir'][0].upper()}{r['top']}-{r['bottom']} f{r['fills']} {r['shown']} || 우리: " + "; ".join(desc(c) for c in sh) + f" || {ps}", flush=True)
