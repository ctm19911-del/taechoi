"""쿠박스 최종 검증: 수정 모델(tpAfterFill) + 보수 비용.

입력: results/bt_best_taf{,_nofast,_ml05}_<tf>_trades.csv
  (M1=<1분봉.csv> EV=1 XCFG='{"tpAfterFill": true, ...}' TAG=_taf... python3 sim/bt_best.py <tf> <bars.csv>)
모델: 새 체결이 난 봉의 목표 도달은 1분봉으로 체결 뒤인지 확인(체결 전 고/저점은 익절 아님, 같은 1분봉이면 손절) — sim/cuong.py tpAfterFill.
비용: 수수료 0.04% 모든 체결, 슬리피지 0.05% 손절·본절 청산에만(진입·익절은 지정가), 펀딩 8시간 0.01% 보유 시간 비례(항상 비용).
R = 손익 / 체결 물량의 처음 SL까지 위험. 기준: 평균 R ≥ +0.15, 앞·뒤 절반 모두 플러스, 50건 이상.
출력: results/bt_final_summary.md, results/bt_final_summary.csv
"""
import json, os
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
FEE, SLIP, FUND, TP1_FRAC = 0.0004, 0.0005, 0.0001, 0.30
H8 = 8 * 3600 * 1000
ms = lambda s: pd.Timestamp(s, tz="UTC").value // 10**6
MID = (ms("2020-01-01") + ms("2026-12-20")) / 2
CUT = ms("2026-10-01")
TFS = [(1, "1분"), (5, "5분"), (15, "15분"), (60, "1시간"), (240, "4시간")]
# 필터는 12-21 앞 절반 선택 그대로 (다시 고르지 않음)
FILT = {1: ("_ml05", "로스 0.5% 미만 제외"), 5: ("_ml05", "로스 0.5% 미만 제외"), 15: ("_ml05", "로스 0.5% 미만 제외"),
        60: ("_nofast", "fast 끔"), 240: ("_nofast", "fast 끔")}


def cost_R(row, bar):
    d = 1 if row.dir == "롱" else -1
    ev = json.loads(row.ev)
    units, filled, pnl, fc = [], [], 0.0, 0.0
    for e in ev:
        if e[0] == "fill":
            units.append([e[2], 1 / 3, e[1]]); filled.append(e[2]); pnl -= FEE * e[2] / 3
        elif e[0] == "tp1":
            for u in units:
                q = u[1] * TP1_FRAC
                pnl += q * ((e[2] - u[0]) * d - FEE * e[2]); fc += q * u[0] * FUND * (e[1] + bar - u[2]) / H8; u[1] -= q
        elif e[0] == "end":
            stop = not ("TP2" in e[2] or e[2] == "데이터 끝")
            px = e[4] if not stop else e[3]
            c = FEE + (SLIP if stop else 0)
            for u in units:
                pnl += u[1] * ((px - u[0]) * d - c * px); fc += u[1] * u[0] * FUND * (e[1] + bar - u[2]) / H8; u[1] = 0
    risk = sum(abs(p - row.sl0x) for p in filled) / 3
    return (pnl - fc) / risk if risk > 0 else 0.0


def stats(g):
    g = g.sort_values("endT"); r = g.Rc.values
    cum = np.cumsum(r); dd = (np.maximum.accumulate(np.concatenate([[0], cum]))[1:] - cum).max() if len(r) else 0
    st = mx = 0
    for x in r:
        st = st + 1 if x < 0 else 0; mx = max(mx, st)
    f, b = g[g.t < MID], g[g.t >= MID]
    return dict(n=len(r), win=round((r > 0).mean() * 100, 1), R=round(r.mean(), 3), RF=round(f.Rc.mean(), 3), RB=round(b.Rc.mean(), 3),
                Rpre=round(g[g.t < CUT].Rc.mean(), 3), mdd=round(dd, 1), maxL=mx, Rmodel=round(g.R.mean(), 3), amb=int(g.ambStop.sum()))


if __name__ == "__main__":
    rows = []
    md = ["# 쿠박스 최종 검증 (수정 모델 + 보수 비용, 2020-01 ~ 2026-12)\n", __doc__.split("\n", 1)[1].split("출력:")[0], "",
          "| TF | 설정 | 건수 | 승률% | 평균R | 앞R | 뒤R | 튜닝 전R(<2026-10) | 최대 낙폭R | 최대 연속 손실 | 비용 전R | 같은 1분봉 손절 | 기준 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for tf, nm in TFS:
        for tag, lab in [("", "BEST"), FILT[tf]]:
            g = pd.read_csv(os.path.join(ROOT, f"bt_best_taf{tag}_{tf}_trades.csv"))
            g = g[g.t.notna()].copy()
            g["Rc"] = [cost_R(r, tf * 60000) for r in g.itertuples()]
            s = stats(g)
            ok = s["R"] >= 0.15 and s["RF"] > 0 and s["RB"] > 0 and s["n"] >= 50
            lab2 = lab if tag == "" else f"BEST+{lab}"
            md.append(f"| {nm} | {lab2} | {s['n']} | {s['win']} | {s['R']} | {s['RF']} | {s['RB']} | {s['Rpre']} | {s['mdd']} | {s['maxL']} | "
                      f"{s['Rmodel']} | {s['amb']} | {'통과' if ok else '탈락'} |")
            rows.append(dict(tf=tf, cfg=lab2, **s, passed=ok))
    md.append("\n비용 전R = 수정 모델의 수수료 0.04%만 반영한 R. 앞/뒤 절반 = 2023-06-26 기준.")
    open(os.path.join(ROOT, "bt_final_summary.md"), "w").write("\n".join(md) + "\n")
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, "bt_final_summary.csv"), index=False)
    print("\n".join(md))
