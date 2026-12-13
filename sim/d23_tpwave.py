"""TP wave hypothesis for C12/C16/C17 (30s short box 47108-46950, mid 47029.6):
TP wave = (H = 46999.9 spike, L = latest swing low before the spike not broken by price up to screen time).
Swing lows = confirmed pivot lows of each zigzag level (S/M/L/X, EXP config). Compare TP1/TP2 formulas."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from startexp import EXP
from cuong import Sim, load, ms, TF_MIN
from datetime import datetime, timezone
f = lambda t: datetime.fromtimestamp(t / 1000, timezone.utc).strftime('%H:%M:%S')
MID, H = 47029.6, 46999.9; Ht = ms("2026-12-06T16:20:30Z")
S = {"C12": ("2026-12-06T17:17:39Z", 46661, 46453), "C16": ("2026-12-06T17:42:39Z", 46661, 46453), "C17": ("2026-12-06T17:49:39Z", 46350, 45536)}
sim = Sim(EXP, TF_MIN["30s"]); piv = {k: [] for k in range(4)}; prev = [None] * 4
bars = [b for b in load("30s") if ms("2026-12-05T20:00:00Z") <= b[0] < ms("2026-12-06T17:50:00Z")]
for b in bars:
    sim.step(*b)
    for k, lg in enumerate(sim.legs):
        if lg.lastLb is not None and lg.lastLb != prev[k]:
            piv[k].append((lg.lastL, sim.ts[lg.lastLb])); prev[k] = lg.lastLb
for sid, (scr, tp1r, tp2r) in S.items():
    T = ms(scr); lowAfter = lambda t: min(b[3] for b in bars if t < b[0] < T - T % 30000)
    print(f"== {sid} @{scr[11:19]} 쿠엉 TP1 ≈{tp1r} TP2 {tp2r}")
    for k in range(4):
        c = [(v, t) for v, t in piv[k] if t < Ht and lowAfter(t) >= v]
        if not c: print("  ", "SMLX"[k], "없음"); continue
        L, t = c[-1]; R = H - L
        print(f"   {'SMLX'[k]}: 깨지지 않은 최근 저점 {L} @{f(t)} | 중간기준 0.53 {MID - 0.53 * (MID - L):.1f}  H-0.5R {H - 0.5 * R:.1f} | H-0.786R {H - 0.786 * R:.1f}  H-1.13R {H - 1.13 * R:.1f}")
