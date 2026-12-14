"""버전별 채점(samples.csv 'version' 열: 신버전 / 구버전C / v0.9.8 / v0.9.3). 주 모델(BEST·EXP) 목표 = 신버전(B·A·D).
사용: python3 sim/score_ver.py                      # 기본 설정 전부
      python3 sim/score_ver.py BEST,EXP            # 고른 설정만
      ROWS=B11,B12 python3 sim/score_ver.py BEST   # 그 행들의 박스 비교 줄도 출력
설정 이름: cascade1, cascade2, v098, BEST, EXP, EXP+묶음, EXP+묶음+regenHL1"""
import sys, os, io, contextlib; sys.path.insert(0, "/home/user/cuong/sim")
from multiprocessing import Pool
from startexp import BEST, EXP
from score import read
BUNDLE = {"zzBaseRaw": 2, "zzBaseRawTf": 0.25, "zzRetM": 0.618, "zzRetOr": True, "zzRetMin": 0.435, "minLegSecK": 0.56}
V098 = {**BEST, "useZigzag": False, "autoLen": False, "zzBase": 0, "lenSi": 5, "lenMi": 18, "lenLi": 10**7, "useXL": False, "tpWave": 1}
def CF():
    from d43_tent import F
    return F
CFGS = {"BEST": lambda: BEST, "EXP": lambda: EXP, "EXP+묶음": lambda: {**EXP, **BUNDLE}, "EXP+묶음+regenHL1": lambda: {**EXP, **BUNDLE, "regenHL": 1},
        "v098": lambda: V098, "cascade1": lambda: {**CF(), "cascade": 5}, "cascade2": lambda: {**CF(), "cascade": -1}}
VERS = ["신버전", "구버전C", "v0.9.8", "v0.9.3"]
ver = {r["id"]: r.get("version", "?") for r in read("samples.csv")}
WANT = [x for x in os.environ.get("ROWS", "").split(",") if x]
def run(name):
    from score import evaluate
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): s, res, aux = evaluate(CFGS[name](), verbose=bool(WANT))
    lines = [l for l in buf.getvalue().splitlines() if l.split(" ")[0] in WANT]
    return name, [(r["id"], bool(r["all"])) for r in res], sum(a["ok"] for a in aux), len(aux), lines
if __name__ == "__main__":
    sel = sys.argv[1].split(",") if len(sys.argv) > 1 else list(CFGS)
    with Pool(min(4, len(sel))) as p:
        out = p.map(run, sel)
    print("설정".ljust(20) + "".join(f"{v:>14}" for v in VERS) + "   묶음별(B/A/C/D/E)   aux")
    for name, res, ax, an, lines in out:
        cell = []
        for v in VERS:
            rs = [ok for i, ok in res if ver.get(i) == v]
            cell.append(f"{sum(rs)}/{len(rs)}")
        g = {k: f"{sum(ok for i, ok in res if i[0] == k)}/{sum(1 for i, _ in res if i[0] == k)}" for k in "BACDE"}
        print(name.ljust(20) + "".join(f"{c:>14}" for c in cell) + "   " + " ".join(f"{k}{g[k]}" for k in "BACDE") + f"   {ax}/{an}")
    for name, res, ax, an, lines in out:
        print(f"-- {name} 맞은 행:", " ".join(i for i, ok in res if ok))
        for l in lines: print("   " + l)
