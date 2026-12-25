import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
"""최소 파동 크기(minLeg = in_16) × 상위 TF 채점. 사용: python3 sim/score_minleg_htf.py [--only A,C',D'] (탭 구분: 설정, (a) v2, (b) 전체, (c) 구버전 v0.9, 일치 id)"""
import mtf, cuong as C, score as S
Z={**C.DEFAULTS,**C.Z}
mtf.RULES["h60_240"]=lambda tf:[h for h in ("60","240") if tf in mtf.ORDER and C.TF_MIN[h]>C.TF_MIN[tf]]
ver={r["id"]:r.get("version","") for r in S.read("samples.csv")}
def run(lab,ml,rule,mode):
    _,res,_=mtf.evaluate_ab({**Z,"minLeg":ml},rule,mode,False,False)
    ok={r['id'] for r in res if r['all']}
    grp=lambda v:[r for r in res if (v is None or ver.get(r['id'])==v)]
    sc=lambda v:f"{sum(r['all'] for r in grp(v))}/{len(grp(v))}"
    print(f"{lab}\t{sc('v2')}\t{sc(None)}\t{sc('v0.9')}\t{','.join(sorted(ok))}",flush=True)
jobs=[("A Z",1.0,"none","merge"),("B 1.6",1.6,"none","merge"),
      ("C next2 차트봉",1.0,"next2","inject"),("D 1.6+next2 차트봉",1.6,"next2","inject"),
      ("C' 60·240 상위봉",1.0,"h60_240","merge"),("D' 1.6+60·240 상위봉",1.6,"h60_240","merge")]
import argparse
ap = argparse.ArgumentParser()
ap.add_argument("--only", help="쉼표로 고른 설정만 계산, 민감도 표 생략. 예: --only A,C',D' (고를 수 있는 것: A B C D C' D')")
args = ap.parse_args()
if args.only:
    want = [x.strip() for x in args.only.split(",") if x.strip()]
    keys = {j[0].split()[0]: j for j in jobs}
    bad = [w for w in want if w not in keys]
    if bad:
        sys.exit(f"모르는 설정: {bad} (고를 수 있는 것: {' '.join(keys)})")
    jobs = [keys[w] for w in want]
else:
    jobs += [(f"D {m}", m, "next2", "inject") for m in (1.2, 1.4, 1.5, 1.7, 2.0)]
    jobs += [(f"D' {m}", m, "h60_240", "merge") for m in (1.2, 1.4, 1.5, 1.7, 2.0)]
for j in jobs: run(*j)
