"""D2/D3 check: big wave 51104.4/46182.9 on several TFs with fixed XL reversal % (BTCX = Binance + TV 12-11)."""
import sys, json
sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST
from score import snapshots
from cuong import ms, iso
T = ms("2026-12-11T14:09:07Z")
base = {**BEST, "ovlFast": True}
for x in [2.0, 2.5, 3.0, 4.0, 5.0]:
    cfg = {**base, "zzDevX": x}
    print(f"== zzDevX {x}")
    for tf in ["1", "3", "5", "15", "60", "240"]:
        s = snapshots(cfg, tf, [T], None, "BTCX")[T]
        # XL up-leg with H 51104.4: which L?
        Ls = sorted({b.L for b in list(s.live()) + list(s.ended) + list(s.pool) if abs(b.H - 51104.4) < 0.5 and b.dir == 1})
        big = [b for b in s.live() if abs(b.H - 51104.4) < 0.5 and abs(b.L - 46182.9) < 0.5 and b.dir == 1]
        sn = s.snapshot(); o = sn["long"]
        print(f"  {tf:>3} L(H51104) {Ls}  big: " + "; ".join(f"{'F' if b.fast else 'N'} {b.top:.0f}-{b.bot:.0f} f{b.fills} lvl{b.lvl}" for b in big)
              + f" | long main: " + (f"{o['top']:.0f}-{o['bot']:.0f} f{o['fills']} m{o['mode']} H{o['H']}/L{o['L']}" if o else "-"))
