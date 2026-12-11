"""Step 2 checks against v95 server results (task sheet)."""
import sys
from cuong import Z, run_full, ms, iso

def show(tag, s):
    for d in ("long", "short"):
        o = s[d]
        if o is None:
            print(f"  {tag} {d}: none"); continue
        print(f"  {tag} {d}: {o['top']:.1f}-{o['bot']:.1f} SL {o['sl']:.1f} fills {o['fills']} mode {o['mode']} "
              f"kind {o['kind']} H {o['H']} L {o['L']} born {iso(o['born'])}")

def trace(sim, H, L, d=1, fast=False):
    for b in sim.boxes:
        if abs(b.H - H) < .5 and abs(b.L - L) < .5 and b.dir == d and b.fast == fast:
            print(f"    id{b.drawId} kind {b.kind} born {iso(b.born)} fill {iso(b.fillT)} fills {b.fills} "
                  f"tp1 {b.tp1Hit} end {iso(b.endT)} {b.endTxt}")

start = ms(sys.argv[1]) if len(sys.argv) > 1 else None
for tf, T in (("30", "2026-12-08T16:30"), ("15", "2026-12-08T16:45"), ("1", "2026-12-08T18:43")):
    show(f"{tf}m {T[11:]}Z", run_full(Z, tf, ms(T), start).snapshot())
print("ghost long 48750/45500.7 15m (expect fill 12-07 14:30, TP1, end 12-08 16:00 breakeven):")
trace(run_full(Z, "15", ms("2026-12-08T17:00"), start), 48750, 45500.7)
print("Z+onePos+useArm+armK0.1 15m 46517 box (expect fills 0, born 12-07 21:15):")
s = run_full({**Z, "onePos": True, "useArm": True, "armK": 0.1}, "15", ms("2026-12-08T16:45"), start)
trace(s, 48250, 46045.3)
