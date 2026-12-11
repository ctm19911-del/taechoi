"""rangeExpire / posCool: when does the range short 51410-50212 end, and do D2 (1h) / D3 (3m) / B·A still hold."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST; from score import snapshots; from score_min import run; from cuong import Sim, load, iso, ms
for re_, pc in [(False, 0), (True, 0), (True, 1)]:
    cfg = {**BEST, "ovlFast": True, "zzDevX": 3.0, "rangeExpire": re_, "posCool": pc}
    r = run(cfg); print(f"rangeExpire {int(re_)} posCool {pc}  BA {r['rows']} {sum(map(int, r['rows']))}/20")
    for tf, t in [("60", "2026-12-11T14:09:07Z"), ("3", "2026-12-11T14:15:22Z"), ("15", "2026-12-11T14:09:07Z"), ("5", "2026-12-11T14:09:07Z")]:
        T = ms(t); s = snapshots(cfg, tf, [T], None, "BTCX")[T]; sn = s.snapshot()
        sh = [o for o in list(s.ended) + list(s.live()) if o.dir == -1 and abs(o.top - 51409.5) < 2]
        big = [b for b in list(s.live()) + list(s.ended) if abs(b.H - 51104.4) < .5 and abs(b.L - 46182.9) < .5 and b.dir == 1 and not b.fast]
        o = sn["long"]
        print(f"  {tf:>2}m short:" + ",".join(f"f{x.fills} done{int(x.done)} exp{int(getattr(x,'expired',False))} {getattr(x,'endTxt','') or ''}" for x in sh)
              + " | N:" + (",".join(f"{b.top:.0f} f{b.fills} done{int(b.done)}" for b in big) or "-")
              + f" | long main {o['top']:.0f} f{o['fills']} m{o['mode']}" if o else "")
    # exact expiry bar on 1h
    sm = Sim(cfg, 60)
    for b in load("60", "BTCX"):
        sm.step(*b)
        x = [o for o in list(sm.act) + list(sm.pool) if o is not None and getattr(o, "expired", False) and abs(o.top - 51409.5) < 2]
        if x: print("  1h expired at", iso(b[0])); break
