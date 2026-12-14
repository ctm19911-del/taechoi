"""TF 불변성 확인: 같은 시각(12-08 16:32Z, 18:43Z)에 1·5·15·30분 차트의 cascade 레벨별 현재 파동(마지막 L→H, H→L)."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import run_full, ms, iso
from startexp import BEST
K = int(sys.argv[1]) if len(sys.argv) > 1 else 5
C = {**BEST, "cascade": K, "cascN": 10, "cascS": 3, "cascM": 1, "zzBase": 0}
for T in ("2026-12-08T16:32:00Z", "2026-12-08T18:43:00Z"):
    print("==", T)
    for tf in ("1", "5", "15", "30"):
        sim = run_full(C, tf, ms(T) - int(float(tf) * 60000))
        for k, lst in enumerate(sim.casc.sw):
            tail = " ".join(f"{'H' if t == 1 else 'L'}{v:.0f}@{iso(sim.ts[b])[5:16]}" for t, v, b in lst[-4:])
            print(f"  {tf:>2}m lvl{k} n={len(lst):4} {tail}")
