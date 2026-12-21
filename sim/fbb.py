"""FBB(피보나치 볼린저 밴드) 단독 검증. 새 튜닝 없음.

사용: python3 sim/fbb.py <데이터 폴더(BTC_1m.csv, BTC_5m.csv, BTC_15m.csv)>
출력: results/fbb_summary.md, results/fbb_summary.csv, results/fbb_<tf>_trades.csv

FBB (TradingView 기본 지표 'Fibonacci Bollinger Bands'와 같은 식): 소스 hlc3, 기준선 = VWMA(hlc3, 200),
dev = 3.0 × stdev(hlc3, 200) (모표준편차, ta.stdev 기본), 1.0선 = 기준선 ± dev.
규칙
- 진입: 직전 봉까지로 계산한 아래 1.0선에 저가가 닿으면 롱(가격 = min(시가, 1.0선)), 위 1.0선에 고가가 닿으면 숏. 한 번에 한 포지션.
- 손절: 진입가 대비 0.5%. 목표: FBB 기준선(매 봉 직전 봉 값으로 갱신).
- 진입 봉에서는 손절만 확인(목표는 다음 봉부터, 체결 전 가격을 익절로 치지 않음). 같은 봉 손절·목표면 손절.
- 비용: 수수료 0.04% 진입·청산, 슬리피지 0.05% 손절 청산만, 펀딩 8시간 0.01% 보유 시간 비례(항상 비용).
- 10분봉은 1분봉을 묶어 만듦.
"""
import os, sys
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
FEE, SLIP, FUND, SL = 0.0004, 0.0005, 0.0001, 0.005
LEN, MULT = 200, 3.0
ms = lambda s: pd.Timestamp(s, tz="UTC").value // 10**6
MID = (ms("2020-01-01") + ms("2026-12-20")) / 2


def fbb(B):
    src = (B.h + B.l + B.c) / 3
    vw = (src * B.v).rolling(LEN).sum() / B.v.rolling(LEN).sum()
    dev = MULT * src.rolling(LEN).std(ddof=0)
    return vw.values, (vw - dev).values, (vw + dev).values


def agg(B1, m):
    g = B1.assign(k=B1.t // (m * 60000))
    a = g.groupby("k").agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"))
    return a.reset_index(drop=True)


def backtest(B, tfm):
    t, o, h, l, c = (B[k].values for k in "tohlc")
    mid, lo, hi = fbb(B)
    bar = tfm * 60000
    rows, pos = [], None
    for i in range(1, len(t)):
        if pos is None:
            if np.isnan(lo[i - 1]):
                continue
            d = 1 if l[i] <= lo[i - 1] else -1 if h[i] >= hi[i - 1] else 0
            if d == 0 or (l[i] <= lo[i - 1] and h[i] >= hi[i - 1]):
                continue
            e = min(o[i], lo[i - 1]) if d == 1 else max(o[i], hi[i - 1])
            pos = dict(d=d, e=e, sl=e * (1 - d * SL), t=t[i], i=i)
            if (l[i] <= pos["sl"]) if d == 1 else (h[i] >= pos["sl"]):
                x, why = pos["sl"], "손절"
            else:
                continue
        else:
            d, sl, tp = pos["d"], pos["sl"], mid[i - 1]
            if (l[i] <= sl) if d == 1 else (h[i] >= sl):
                x, why = sl, "손절"
            elif (h[i] >= tp) if d == 1 else (l[i] <= tp):
                x, why = max(tp, o[i]) if d == 1 else min(tp, o[i]), "기준선"
            else:
                continue
        d, e = pos["d"], pos["e"]
        cost = FEE * e + FEE * x + (SLIP * x if why == "손절" else 0) + e * FUND * (t[i] + bar - pos["t"]) / (8 * 3600 * 1000)
        pct = ((x - e) * d - cost) / e * 100
        rows.append(dict(t=pos["t"], endT=t[i], dir="롱" if d == 1 else "숏", e=round(e, 2), x=round(x, 2), end=why, pct=round(pct, 4)))
        pos = None
    return pd.DataFrame(rows)


def stats(g):
    p = g.sort_values("endT").pct.values
    cum = np.cumsum(p)
    dd = (np.maximum.accumulate(np.concatenate([[0], cum]))[1:] - cum).max() if len(p) else 0
    f, b = g[g.t < MID], g[g.t >= MID]
    return dict(n=len(p), win=round((p > 0).mean() * 100, 1), pct=round(p.mean(), 4), sum=round(p.sum(), 1),
                F=round(f.pct.mean(), 4), nF=len(f), B=round(b.pct.mean(), 4), nB=len(b), mdd=round(dd, 1))


def main(ddir):
    B1 = pd.read_csv(os.path.join(ddir, "BTC_1m.csv"))
    sets = [(5, pd.read_csv(os.path.join(ddir, "BTC_5m.csv"))), (10, agg(B1, 10)), (15, pd.read_csv(os.path.join(ddir, "BTC_15m.csv")))]
    md = ["# FBB(200, 3.0) 단독 검증 — 1.0선 닿으면 역방향, 손절 0.5%, 목표 기준선\n", __doc__.split("\n", 3)[3].split("\n\"\"\"")[0], "",
          "| TF | 방향 | 건수 | 승률% | 건당 손익% | 합계% | 앞 건당% (건수) | 뒤 건당% (건수) | 최대 낙폭% |", "|---|---|---|---|---|---|---|---|---|"]
    out = []
    for tf, B in sets:
        g = backtest(B, tf)
        g.to_csv(os.path.join(ROOT, f"fbb_{tf}_trades.csv"), index=False)
        for lab, x in [("전체", g), ("롱", g[g.dir == "롱"]), ("숏", g[g.dir == "숏"])]:
            s = stats(x)
            out.append(dict(tf=tf, side=lab, **s))
            md.append(f"| {tf}분 | {lab} | {s['n']} | {s['win']} | {s['pct']:+.4f} | {s['sum']:+.1f} | {s['F']:+.4f} ({s['nF']}) | {s['B']:+.4f} ({s['nB']}) | {s['mdd']} |")
    md.append("\n손익%는 진입가 대비, 비용 포함. 최대 낙폭% = 건당 손익% 누적합의 최고점 대비 최대 하락(복리 아님, 1건 1단위). 앞/뒤 절반 = 2023-06-26 기준.")
    open(os.path.join(ROOT, "fbb_summary.md"), "w").write("\n".join(md) + "\n")
    pd.DataFrame(out).to_csv(os.path.join(ROOT, "fbb_summary.csv"), index=False)
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1])
