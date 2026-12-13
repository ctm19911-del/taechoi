"""D9 (15s) / D19 (30s): box with price inside but unfilled — why (arm / onePos / touch order)."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST; from score import snapshots; from cuong import ms, iso
cfg = {**BEST, "ovlFast": True, "zzDevX": 3.0, **(eval(sys.argv[1]) if len(sys.argv) > 1 else {})}
for name, tf, t, top in [("D9", "15s", "2026-12-11T14:50:24Z", 45917), ("D19", "30s", "2026-12-11T16:52:24Z", 46435)]:
    T = ms(t); s = snapshots(cfg, tf, [T], None, "BTCUSDT")[T]
    sn = s.snapshot(); o = sn["long"]
    print(name, tf, "main long:", (f"{o['top']:.1f}-{o['bot']:.1f} sl{o['sl']:.1f} f{o['fills']} m{o['mode']} H{o['H']}/L{o['L']} born {iso(o['born'])}" if o else "-"),
          "| short:", (f"{sn['short']['top']:.1f} f{sn['short']['fills']} m{sn['short']['mode']}" if sn['short'] else "-"))
    for b in list(s.live()) + list(s.ended)[-5:]:
        if b.dir == 1 and abs(b.top - top) < 25:
            print("   box", round(b.top, 1), round(b.z2, 1), "fills", b.fills, "armed", b.armed, "touched", b.touched, "touchBlocked", b.touchBlocked,
                  "done", b.done, "fast", b.fast, "H", b.H, "L", b.L, "born", iso(b.born), "posSt", s.posSt)
