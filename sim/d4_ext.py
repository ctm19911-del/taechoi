import sys, json
sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST
from score import snapshots
from score_min import run
from cuong import ms
base = {**BEST, "ovlFast": True, **json.loads(sys.argv[1] if len(sys.argv)>1 else "{}")}
xs = [float(x) for x in (sys.argv[2] if len(sys.argv)>2 else "3.0").split(",")]
def desc(sn, d):
    o = sn[d]
    return (f"{o['top']:.0f}-{o['bot']:.0f} f{o['fills']} m{o['mode']} {'F' if o.get('fast') else 'N'} H{o['H']}/L{o['L']}" if o else "-")
for rx in [False, True]:
  for x in xs:
    cfg = {**base, "zzDevX": x, "zzRevExt": rx}
    r = run(cfg)
    out = [f"ext={int(rx)} X{x} BA {r['rows']} ({sum(map(int,r['rows']))}/20)"]
    for tf, t in [("60","2026-12-11T14:09:07Z"),("3","2026-12-11T14:15:22Z"),("15","2026-12-11T14:09:07Z")]:
        T = ms(t); s = snapshots(cfg, tf, [T], None, "BTCX")[T]; sn = s.snapshot()
        big = [b for b in s.live() if abs(b.H-51104.4)<0.5 and abs(b.L-46182.9)<0.5 and b.dir==1]
        out.append(f"  {tf:>2}m L:{desc(sn,'long')} | S:{desc(sn,'short')} | big:" + ",".join(f"{'F' if b.fast else 'N'}{b.top:.0f} f{b.fills}" for b in big))
    print("\n".join(out), flush=True)
