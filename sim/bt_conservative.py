"""쿠박스 BEST+필터(4시간, fast 끔) 보수적 재계산.

입력: results/bt_best_nofast_ev_240_trades.csv (EV=1 XCFG='{"showFast": false}' TAG=_nofast_ev python3 sim/bt_best.py 240 ...)
      1분봉 CSV (t,o,h,l,c,v)
사용: python3 sim/bt_conservative.py <BTC_1m.csv>
출력: results/bt_cons_240_trades.csv, results/bt_cons_240_summary.md

규칙
1. 같은 봉 진입·익절: 익절 이벤트(TP1 또는 TP2 종료)가 체결과 같은 4시간 봉이면 그 봉의 1분봉을 확인.
   - 그 봉에서 처음 체결된 단계 가격에 처음 닿은 1분봉을 찾고, 그 1분봉에서 목표도 닿았으면 순서 모름 → 손절.
   - 다음 1분봉부터 4시간 봉 끝까지: 손절선 먼저 확인(같은 1분봉이면 손절), 그다음 목표. 목표가 먼저면 모델 결과 유지.
   - 4시간 봉 안에서 체결 뒤 목표에 닿지 않았으면(목표가 체결 전이었음) 확인 안 됨 → 손절.
   - 손절 처리: 그 봉까지 체결된 물량 전부를 그때의 손절선(TP1 전이면 처음 SL, TP1 뒤면 평단)에서 청산, 이후 이벤트는 버림.
2. 비용: 수수료 0.04%·슬리피지 0.05%를 진입·청산 모든 체결에 불리하게 적용(지정가 체결 포함, 보수적).
   펀딩비 8시간마다 0.01%, 물량별 보유 시간 비례(체결 봉 시작 ~ 청산 봉 끝), 항상 비용으로 처리.
3. R = 손익 / 체결 물량의 처음 SL까지 위험(비용 제외). 승 = R > 0.
"""
import json, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
BAR = 4 * 3600 * 1000
FEE, SLIP, FUND = 0.0004, 0.0005, 0.0001
TP1_FRAC = 0.30
CUT = pd.Timestamp("2026-10-01", tz="UTC").value // 10**6


def load1m(path):
    m = pd.read_csv(path, usecols=[0, 2, 3])
    return m.iloc[:, 0].values.astype(np.int64), m.iloc[:, 1].values, m.iloc[:, 2].values


def confirm(T, d, fill_px, tp, sl, M):
    """True = 1분봉에서 체결 → 목표 순서 확인, False = 확인 안 됨(손절 처리)."""
    t, h, l = M
    i0, i1 = np.searchsorted(t, T), np.searchsorted(t, T + BAR)
    hitF = (l[i0:i1] <= fill_px) if d == 1 else (h[i0:i1] >= fill_px)
    if not hitF.any():
        return False
    k = i0 + int(np.argmax(hitF))
    tpHit = lambda j: h[j] >= tp if d == 1 else l[j] <= tp
    slHit = lambda j: l[j] <= sl if d == 1 else h[j] >= sl
    if tpHit(k):
        return False
    for j in range(k + 1, i1):
        if slHit(j):
            return False
        if tpHit(j):
            return True
    return False


def run(row, M, check=True, slip=True, fund=True):
    d = 1 if row.dir == "롱" else -1
    ev = json.loads(row.ev)
    sl0 = row.sl0x
    fillT = {}
    for e in ev:
        if e[0] == "fill":
            fillT.setdefault(e[1], []).append(e[2])
    # 1. 같은 봉 진입·익절 확인
    conflict, cut = 0, None
    if check:
        tp1done = False
        for n, e in enumerate(ev):
            isTp = e[0] == "tp1" or (e[0] == "end" and "TP2" in e[2])
            if isTp and e[1] in fillT:
                filled = [x[2] for x in ev[:n] if x[0] == "fill"]
                sl = sl0 if not tp1done else sum(filled) / len(filled)
                tp = e[2] if e[0] == "tp1" else e[4]
                conflict = 1
                if not confirm(e[1], d, fillT[e[1]][0], tp, sl, M):
                    cut = (n, e[1], sl)
                    break
            if e[0] == "tp1":
                tp1done = True
        if cut:
            n, T, sl = cut
            ev = [x for x in ev[:n] if x[0] != "end"] + [["end", T, "1분 확인 안 됨: 손절", sl, None]]
    c = FEE + (SLIP if slip else 0)
    units, filled, pnl, fcost = [], [], 0.0, 0.0
    endTxt, endT = "", None
    for e in ev:
        if e[0] == "fill":
            units.append([e[2], 1 / 3, e[1]]); filled.append(e[2])
            pnl -= c * e[2] / 3
        elif e[0] == "tp1":
            for u in units:
                q = u[1] * TP1_FRAC
                pnl += q * ((e[2] - u[0]) * d - c * e[2])
                if fund:
                    fcost += q * u[0] * FUND * (e[1] + BAR - u[2]) / (8 * 3600 * 1000)
                u[1] -= q
        elif e[0] == "end":
            endT, endTxt = e[1], e[2]
            px = e[4] if "TP2" in endTxt else (row.close_last if endTxt == "데이터 끝" else e[3])
            for u in units:
                pnl += u[1] * ((px - u[0]) * d - c * px)
                if fund:
                    fcost += u[1] * u[0] * FUND * (endT + BAR - u[2]) / (8 * 3600 * 1000)
                u[1] = 0
    pnl -= fcost
    risk = sum(abs(p - sl0) for p in filled) / 3
    return dict(R=pnl / risk if risk > 0 else 0.0, endT=endT, end=endTxt, conflict=conflict, cut=int(cut is not None),
                fundR=fcost / risk if risk > 0 else 0.0)


def stats(g):
    g = g.sort_values("endT")
    r = g.R.values
    streak = mx = 0
    for x in r:
        streak = streak + 1 if x < 0 else 0
        mx = max(mx, streak)
    cum = np.cumsum(r)
    dd = (np.maximum.accumulate(np.concatenate([[0], cum]))[1:] - cum).max() if len(r) else 0
    return dict(n=len(r), win=round((r > 0).mean() * 100, 1), R=round(r.mean(), 3), sumR=round(r.sum(), 1),
                maxLoss=mx, mdd=round(dd, 2))


def main(p1m):
    tr = pd.read_csv(os.path.join(ROOT, "bt_best_nofast_ev_240_trades.csv"))
    tr = tr[tr.t.notna()].reset_index(drop=True)
    M = load1m(p1m)
    tr["close_last"] = [float(json.loads(e)[-1][4]) if "데이터 끝" in e else 0 for e in tr.ev]
    steps = [("모델 그대로 (수수료 0.04%)", dict(check=False, slip=False, fund=False)),
             ("+ 1분봉 순서 확인", dict(check=True, slip=False, fund=False)),
             ("+ 슬리피지 0.05%", dict(check=True, slip=True, fund=False)),
             ("+ 펀딩비 (최종)", dict(check=True, slip=True, fund=True))]
    res = {}
    for name, kw in steps:
        res[name] = pd.DataFrame([run(r, M, **kw) for r in tr.itertuples()])
    fin = res[steps[-1][0]]
    out = tr[["t", "dir", "lvl", "lossPct", "fills", "end", "R"]].rename(columns={"end": "end_model", "R": "R_model"})
    out = pd.concat([out, fin[["endT", "end", "conflict", "cut", "fundR", "R"]]], axis=1)
    out.to_csv(os.path.join(ROOT, "bt_cons_240_trades.csv"), index=False)

    MID = (pd.Timestamp("2020-01-01", tz="UTC").value // 10**6 + pd.Timestamp("2026-12-20", tz="UTC").value // 10**6) / 2
    md = ["# 쿠박스 BEST+필터 (4시간, fast 끔) 보수적 재계산\n", (__doc__.split("규칙")[1]).replace("\n", "\n> ").join(["규칙\n>", ""]) + "\n",
          f"같은 봉 진입·익절 건: {int(fin.conflict.sum())}건 → 1분봉으로 확인 안 돼 손절 처리: {int(fin.cut.sum())}건. "
          f"평균 펀딩 비용: {fin.fundR.mean():.3f}R/건.\n",
          "## 1. 단계별 효과 (7년 전체)\n", "| 단계 | 건수 | 승률% | 평균R | 합계R | 최대 연속 손실 | 최대 낙폭(R) |", "|---|---|---|---|---|---|---|"]
    for name, _ in steps:
        g = res[name].assign(t=tr.t)
        s = stats(g)
        md.append(f"| {name} | {s['n']} | {s['win']} | {s['R']} | {s['sumR']} | {s['maxLoss']} | {s['mdd']} |")
    g = out
    md += ["\n## 2. 최종(보수적) 기간별\n", "| 기간 | 건수 | 승률% | 평균R | 합계R | 최대 연속 손실 | 최대 낙폭(R) |", "|---|---|---|---|---|---|---|"]
    for lab, sub in [("7년 전체 (2020-01 ~ 2026-12)", g), ("튜닝 전 (진입 < 2026-10-01)", g[g.t < CUT]),
                     ("튜닝 기간 (진입 ≥ 2026-10-01)", g[g.t >= CUT]), ("앞 절반 (< 2023-06-26)", g[g.t < MID]),
                     ("뒤 절반 (≥ 2023-06-26)", g[g.t >= MID])]:
        s = stats(sub)
        md.append(f"| {lab} | {s['n']} | {s['win']} | {s['R']} | {s['sumR']} | {s['maxLoss']} | {s['mdd']} |")
    g = g.assign(ym=pd.to_datetime(g.endT, unit="ms", utc=True).dt.strftime("%Y-%m"))
    pv = g.groupby("ym").R.agg(["sum", "count"])
    md += ["\n## 3. 월별 손익 (R 합계, 청산 월 기준, 괄호 = 건수)\n",
           "| 연도 | " + " | ".join(f"{m}월" for m in range(1, 13)) + " | 연 합계 |", "|---" * 14 + "|"]
    for y in range(2020, 2027):
        cells, tot = [], 0.0
        for m in range(1, 13):
            k = f"{y}-{m:02d}"
            if k in pv.index:
                cells.append(f"{pv.loc[k, 'sum']:+.1f} ({int(pv.loc[k, 'count'])})"); tot += pv.loc[k, "sum"]
            else:
                cells.append("·")
        md.append(f"| {y} | " + " | ".join(cells) + f" | {tot:+.1f} |")
    neg = (pv["sum"] < 0).sum()
    md.append(f"\n거래가 있었던 {len(pv)}개월 중 손실 월 {neg}개 ({neg / len(pv) * 100:.0f}%), 최악의 달 {pv['sum'].min():+.1f}R ({pv['sum'].idxmin()}), "
              f"최고의 달 {pv['sum'].max():+.1f}R ({pv['sum'].idxmax()}).")
    open(os.path.join(ROOT, "bt_cons_240_summary.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1])
