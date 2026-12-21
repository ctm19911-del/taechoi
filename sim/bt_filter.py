"""쿠박스 BEST 진입 필터 확정 (앞 절반에서 선택 → 뒤 절반 1회 검증).

후보 (모델에 설정으로 넣고 다시 돌린 결과, onePos 상호작용 포함):
  _nofast : showFast=False (fast 박스 끔)
  _ml05   : minLoss=0.5 (로스 폭 0.5% 미만 박스는 체결 안 함, minLossMode 1)
  _both   : 둘 다
선택: TF마다 앞 절반(2023-06-26 이전 첫 체결) 평균 R이 가장 높은 후보 하나. 뒤 절반에서는 다시 고르지 않음.
기준: 전체 평균 R >= +0.15, 앞·뒤 평균 R 모두 > 0, 건수 >= 50.
입력: results/bt_best{,_nofast,_ml05,_both}_<tf>_trades.csv (sim/bt_best.py 출력)
출력: results/bt_filter_summary.md, results/bt_filter_summary.csv
"""
import os
import pandas as pd

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
TFS = [(1, "1분"), (5, "5분"), (15, "15분"), (60, "1시간"), (240, "4시간")]
CANDS = [("_nofast", "fast 끔"), ("_ml05", "로스 0.5% 미만 제외"), ("_both", "둘 다")]
T0 = pd.Timestamp("2020-01-01", tz="UTC").value // 10**6
T1 = pd.Timestamp("2026-12-20", tz="UTC").value // 10**6
MID = (T0 + T1) / 2


def stat(g):
    f, b = g[g.t < MID], g[g.t >= MID]
    return dict(n=len(g), win=round((g.R > 0).mean() * 100, 1) if len(g) else 0, R=round(g.R.mean(), 3),
                nF=len(f), RF=round(f.R.mean(), 3), nB=len(b), RB=round(b.R.mean(), 3))


def load(tag, tf):
    g = pd.read_csv(os.path.join(R, f"bt_best{tag}_{tf}_trades.csv"))
    return g[g.t.notna()]


rows, md = [], ["# 쿠박스 BEST + 진입 필터 (앞 절반 선택 → 뒤 절반 검증)\n",
                "후보는 모델 설정으로 넣고 7년 전체를 다시 돌림(필터로 빠진 박스 자리에 다른 박스가 들어오는 효과 포함). "
                "수수료 0.04% 반영 R. 앞/뒤 절반 = 2023-06-26 기준.\n",
                "기준: 평균 R ≥ +0.15, 앞·뒤 평균 R 모두 플러스, 50건 이상.\n",
                "## 1. 앞 절반에서 후보 비교 (선택은 이 표만 보고 함)\n",
                "| TF | 후보 | 앞 건수 | 앞 승률% | 앞 평균R | 선택 |", "|---|---|---|---|---|---|"]
pick = {}
for tf, nm in TFS:
    best = None
    for tag, lab in CANDS:
        g = load(tag, tf); f = g[g.t < MID]
        r = f.R.mean()
        if best is None or r > best[1]:
            best = (tag, r)
    pick[tf] = best[0]
    base = load("", tf); bf = base[base.t < MID]
    md.append(f"| {nm} | (참고) 필터 없음 | {len(bf)} | {(bf.R > 0).mean() * 100:.1f} | {bf.R.mean():.3f} | |")
    for tag, lab in CANDS:
        g = load(tag, tf); f = g[g.t < MID]
        md.append(f"| {nm} | {lab} | {len(f)} | {(f.R > 0).mean() * 100:.1f} | {f.R.mean():.3f} | {'◀' if tag == best[0] else ''} |")

md += ["\n## 2. 최종 표: 고른 필터 하나를 7년 전체·뒤 절반에 적용\n",
       "| TF | 필터 | 건수 | 승률% | 평균R | 앞 건수 | 앞R | 뒤 건수 | 뒤R | 기준 | (참고) 필터 없음 평균R / 앞R / 뒤R |",
       "|---|---|---|---|---|---|---|---|---|---|---|"]
for tf, nm in TFS:
    tag = pick[tf]; lab = dict(CANDS)[tag]
    s = stat(load(tag, tf)); b = stat(load("", tf))
    ok = s["R"] >= 0.15 and s["RF"] > 0 and s["RB"] > 0 and s["n"] >= 50
    why = [] if ok else [x for x, c in (("평균R<0.15", s["R"] < 0.15), ("앞≤0", s["RF"] <= 0), ("뒤≤0", s["RB"] <= 0), ("<50건", s["n"] < 50)) if c]
    md.append(f"| {nm} | {lab} | {s['n']} | {s['win']} | {s['R']} | {s['nF']} | {s['RF']} | {s['nB']} | {s['RB']} | "
              f"{'통과' if ok else '탈락(' + ', '.join(why) + ')'} | {b['R']} / {b['RF']} / {b['RB']} |")
    rows.append(dict(tf=tf, filter=tag.strip("_"), **s, pass_=ok, base_R=b["R"], base_RF=b["RF"], base_RB=b["RB"]))

open(os.path.join(R, "bt_filter_summary.md"), "w").write("\n".join(md) + "\n")
pd.DataFrame(rows).rename(columns={"pass_": "pass"}).to_csv(os.path.join(R, "bt_filter_summary.csv"), index=False)
print("\n".join(md))
