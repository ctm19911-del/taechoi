from cuong import Z, DEFAULTS, ms, iso
from score import snapshots
B = {**DEFAULTS, **Z, "onePos": True, "useArm": True, "armK": 0.2, "zzDevL": 1.5, "zzDevX": 2.0, "fastTop": 1.1227}
def tr(sim, H, L, d, fast):
    for b in sim.boxes:
        if abs(b.H-H)<.5 and abs(b.L-L)<.5 and b.dir==d and b.fast==fast:
            print(f"   id{b.drawId} k{b.kind} born {iso(b.born)} fill {iso(b.fillT)} f{b.fills} armed {b.armed} done {b.done} end {iso(b.endT)} {b.endTxt}")
for tf, t in (("5", "2026-12-08T16:32:02"), ("1", "2026-12-08T16:40:07")):
    s = snapshots(B, tf, [ms(t)])[ms(t)]
    print(f"== {tf}m {t}")
    print(" long 48250/46045.3 normal:"); tr(s, 48250, 46045.3, 1, False)
    print(" long 48250/46045.3 fast:"); tr(s, 48250, 46045.3, 1, True)
    print(" short 48750/46045.3 normal:"); tr(s, 48750, 46045.3, -1, False)
    print(" ghost long 48750/45500.7:"); tr(s, 48750, 45500.7, 1, False)
    sn = s.snapshot()
    for x in sn["shown"]: print(" shown", x["dir"], round(x["top"],1), round(x["bot"],1), "f", x["fills"], "m", x["mode"], "k", x["kind"], x["H"], x["L"])
    print(" posSt", s.posSt, "lastEnd", sn["lastEnd"])
    for lv,lg in enumerate(s.legs): print(f"  lvl{lv} len{lg.len} zzDir {lg.zzDir} lastH {lg.lastH}@{iso(s.ts[lg.lastHb]) if lg.lastHb is not None else None} lastL {lg.lastL}@{iso(s.ts[lg.lastLb]) if lg.lastLb is not None else None}")
