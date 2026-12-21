import sys, json, time
sys.path.insert(0, "/home/user/cuong/sim")
from score import read, parse_tf, symbol_of, snapshots, px
from cuong import TF_MIN, ms, load, DEFAULTS, Z
import os
BEST = {**json.loads(os.environ.get("XCFG","{}")), **DEFAULTS, **Z, "onePos": True, "useArm": True, "armK": 0.0, "zzDevL": 1.5, "zzDevX": 2.0,
        "fastTop": 1.13, "killThru": 1, "revivePiv": 2, "useRange": True, "rangeAuto": True, "ovlNoFill": True, "minLegK": 0.3, "sameEndBig": True, "cautionFast": True, "zzBase": 3, "zzDevLb": 2.07, "minLoss": 0.25, **json.loads(os.environ.get("XCFG","{}"))}
# BEST+필터 (12-21 확정, 4시간 전용): BEST + fast 박스 끔 (Pine: "1.13~1.27 박스 미리 표시" 끔).
# 앞 절반(2020-01~2023-06)에서 후보 3개(fast 끔 / 로스 0.5% 미만 제외 / 둘 다) 중 선택 → 뒤 절반 1회 검증.
# 4시간 7년: 454건, 승률 59.5%, 평균 +0.30R (앞 +0.234 / 뒤 +0.391), 기준(+0.15R, 앞뒤 플러스, 50건) 통과.
# 1분~1시간은 기준 미달이라 BEST 그대로. 근거: results/bt_filter_summary.md
BEST_FILT = {**BEST, "showFast": False}
BEST_FILT_TF = (240,)
# EXP: 실험 기준 (BEST + ovlFast + zzDevX 3.0 임시 + 불타기 histFire 4/fireNeedP 2/fireDev 1.5 + extTier(extNeedPos: 부모 fast가 손절 봉 전에 체결돼 있었을 때만) — 모두 EXP 전용, extTier는 D14~D17에 없는 박스를 만들어 5-29 BEST에서 내림)
EXP = {**BEST, "ovlFast": True, "zzDevX": 3.0, "histFire": 4, "fireNeedP": 2, "fireDev": 1.5, "extTier": 1, "extNeedPos": True, "promote": True}
NS = [] if __name__ != "__main__" else [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else [500, 1000, 2000, 3000, 5000, 10000, 20000, 0]
only = sys.argv[2] if len(sys.argv) > 2 else ""
def judge(r, sim):
    snap = sim.snapshot(); d = 1 if r["dir"] == "long" else -1
    o = snap[r["dir"]]
    for c in snap["shown"]:
        if c["dir"] == d and abs(c["top"] - px(r["top"])[0]) <= px(r["top"])[1]:
            o = c; break
    want = {"main": 1, "ref": 2, "none": 0}[r["shown"]]
    if not o: return "." if want == 0 else "x"
    p = abs(o["top"] - px(r["top"])[0]) <= px(r["top"])[1] and (not r["bottom"] or abs(o["bot"] - px(r["bottom"])[0]) <= px(r["bottom"])[1])
    if not p: return "x"
    f = r["fills"] == "" or o["fills"] == int(r["fills"])
    m = o["mode"] == want
    return ("O" if f and m else str(o["fills"]) if m else "m")
if __name__ == "__main__":
  pass
for r in (read("samples.csv") if __name__ == "__main__" else []):
    tf, unc = parse_tf(r["tf"]); sym = symbol_of(r)
    if not tf or tf not in TF_MIN or sym is None or r["fills"] == "": continue
    if only and not r["id"].startswith(tuple(only.split(","))): continue
    T = ms(r["screen_utc"]); first = load(tf, sym)[0][0]; ms_tf = TF_MIN[tf] * 60000
    out = []
    for N in NS:
        st = None if N == 0 else T - N * ms_tf
        if st is not None and st < first: out.append(" "); continue
        out.append(judge(r, snapshots(BEST, tf, [T], st, sym)[T]))
    print(f"{r['id']:4} {tf:>3} want f{r['fills']:1} {''.join(out)}", flush=True)
