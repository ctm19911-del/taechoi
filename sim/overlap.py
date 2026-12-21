"""쿠박스 겹침 조건 분석: 개밥 ABC 겹침 / 대브로 겹침 / ★★(셋 다). 새 튜닝 없음.

사용: python3 sim/overlap.py <데이터 폴더(BTC_15m.csv 등)>
입력: results/bt_best_taf_<tf>_trades.csv (BEST + tpAfterFill, EV=1)
출력: results/overlap_summary.md, results/overlap_summary.csv, results/overlap_<tf>_tags.csv

개밥 ABC 겹침 (v4.2 규칙, sim/gaebap/gaebap_v42.pine 그대로):
- 지그재그 2%(확정 시점), 상승 ABC → 숏 셋업, 하락 ABC → 롱 셋업. 진입 구간 = b+1.0L ~ b+1.272L.
- 셋업 활성: 생성 ~ (새 파동 확정 | 구간 도달 전 B 이탈 | 손절선 1.618 도달 | 도달 뒤 확인 캔들 대기 12봉 초과 | 확인 캔들).
- 겹침 = 박스 첫 체결 봉 직전 봉 끝 기준으로 같은 방향 셋업이 활성이고, 박스 [하단, 상단]이 진입 구간과 겹침.
  돈치안 필터·EMA 필터는 조건에 넣지 않음(구간 겹침만).
FBB 겹침: FBB(200, 3.0, sim/fbb.py) 같은 방향 1.0선(롱 = 아래 1.0선, 숏 = 위 1.0선)의 박스 첫 체결 직전 봉 값이 박스 [하단, 상단] 안.
대브로 겹침: daebro.py (TM 완브로의 대브로 🌞만) — 박스 첫 체결 봉 ±3봉 안에 같은 방향 신호.
성적: sim/bt_final.py 비용(수수료 0.04%, 손절 슬리피지 0.05%, 펀딩 8h 0.01%).
"""
import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
FILES = {15: "15m", 60: "1h", 240: "4h"}


def abc_state(o, h, l, c, zz=0.02, cfWait=12):
    """봉마다 처리 뒤 셋업 상태: side(-1/0/1), lv1, lv1272 배열."""
    N = len(c)
    S = np.zeros(N, int); Z1 = np.full(N, np.nan); Z2 = np.full(N, np.nan)
    dirn = 0; extP = extI = None; hiP, hiI, loP, loI = h[0], 0, l[0], 0
    pvP, pvT = [], []
    side = 0; sB = lv1 = lv16 = lv127 = None; touch = None; ext = None
    for i in range(N):
        newPivot = False
        if i > 0:
            if dirn == 0:
                if h[i] > hiP: hiP, hiI = h[i], i
                if l[i] < loP: loP, loI = l[i], i
                if hiP >= loP * (1 + zz) and hiI > loI:
                    pvP.append(loP); pvT.append(-1); dirn = 1; extP, extI = hiP, hiI; newPivot = True
                elif loP <= hiP * (1 - zz) and loI > hiI:
                    pvP.append(hiP); pvT.append(1); dirn = -1; extP, extI = loP, loI; newPivot = True
            elif dirn == 1:
                if h[i] > extP: extP, extI = h[i], i
                elif l[i] <= extP * (1 - zz):
                    pvP.append(extP); pvT.append(1); dirn = -1; extP, extI = l[i], i; newPivot = True
            else:
                if l[i] < extP: extP, extI = l[i], i
                elif h[i] >= extP * (1 + zz):
                    pvP.append(extP); pvT.append(-1); dirn = 1; extP, extI = h[i], i; newPivot = True
        if newPivot:
            side = 0
            if len(pvP) >= 3:
                p0, a, b = pvP[-3:]; t0, ta, tb = pvT[-3:]
                up = t0 == -1 and ta == 1 and tb == -1 and b > p0
                dn = t0 == 1 and ta == -1 and tb == 1 and b < p0
                if up or dn:
                    L = a - p0
                    side = -1 if up else 1; sB = b; lv1 = b + L; lv127 = b + 1.272 * L; lv16 = b + 1.618 * L
                    touch = None; ext = None
        elif side != 0:
            if touch is None:
                if (side == -1 and l[i] < sB) or (side == 1 and h[i] > sB):
                    side = 0
                elif (side == -1 and h[i] >= lv1) or (side == 1 and l[i] <= lv1):
                    touch = i; ext = h[i] if side == -1 else l[i]
                    if (side == -1 and h[i] >= lv16) or (side == 1 and l[i] <= lv16):
                        side = 0
            else:
                ext = max(ext, h[i]) if side == -1 else min(ext, l[i])
                if (side == -1 and ext >= lv16) or (side == 1 and ext <= lv16) or i - touch > cfWait:
                    side = 0
                else:
                    cf = (c[i] < o[i] and c[i] < l[i - 1]) if side == -1 else (c[i] > o[i] and c[i] > h[i - 1])
                    if cf:
                        side = 0
        S[i] = side
        if side != 0:
            Z1[i], Z2[i] = lv1, lv127
    return S, Z1, Z2


def max_dd(r):
    cum = np.cumsum(r)
    return (np.maximum.accumulate(np.concatenate([[0], cum]))[1:] - cum).max() if len(r) else 0.0


def main(ddir):
    import bt_final as bf
    try:
        import daebro
    except ImportError:
        daebro = None
    rows = []
    md = ["# 쿠박스 겹침 조건 성적 (BEST + tpAfterFill, 보수 비용, 2020-01 ~ 2026-12)\n", __doc__.split("\n", 2)[2].split("성적:")[0],
          "", "| TF | 조건 | 건수 | 승률% | 평균R | 앞R | 뒤R | 최대 낙폭R | 비고 |", "|---|---|---|---|---|---|---|---|---|"]
    for tf, f in FILES.items():
        B = pd.read_csv(os.path.join(ddir, f"BTC_{f}.csv"))
        t, o, h, l, c = (B[k].values for k in ["t", "o", "h", "l", "c"])
        S, Z1, Z2 = abc_state(o, h, l, c)
        g = pd.read_csv(os.path.join(ROOT, f"bt_best_taf_{tf}_trades.csv"))
        g = g[g.t.notna()].copy()
        g["Rc"] = [bf.cost_R(r, tf * 60000) for r in g.itertuples()]
        k = np.searchsorted(t, g.t.values.astype(np.int64))
        d = np.where(g.dir.values == "롱", 1, -1)
        kp = np.maximum(k - 1, 0)
        lo, hi = np.minimum(Z1[kp], Z2[kp]), np.maximum(Z1[kp], Z2[kp])
        g["abc"] = (S[kp] == d) & (g.bot.values <= hi) & (g.top.values >= lo)
        if daebro is not None:
            sig = daebro.signals(o, h, l, c, B["v"].values, t, tf)  # +1 롱 🌞, -1 숏, 0 없음
            g["dbr"] = [bool(np.any(sig[max(0, kk - 3):kk + 4] == dd)) for kk, dd in zip(k, d)]
        else:
            g["dbr"] = False
        import fbb as fb
        _, flo, fhi = fb.fbb(B)
        line = np.where(d == 1, flo[kp], fhi[kp])
        g["fbb"] = (g.bot.values <= line) & (g.top.values >= line)
        g["star2"] = g.abc & g.dbr
        g[["t", "dir", "top", "bot", "abc", "dbr", "fbb", "star2", "R", "Rc"]].to_csv(os.path.join(ROOT, f"overlap_{tf}_tags.csv"), index=False)
        for lab, m in [("쿠박스만", np.ones(len(g), bool)), ("+개밥", g.abc.values), ("+대브로", g.dbr.values), ("+FBB", g.fbb.values), ("★★ 셋 다", g.star2.values)]:
            x = g[m].sort_values("endT")
            n = len(x)
            f_, b_ = x[x.t < bf.MID], x[x.t >= bf.MID]
            s = dict(tf=tf, cond=lab, n=n, win=round((x.Rc > 0).mean() * 100, 1) if n else None, R=round(x.Rc.mean(), 3) if n else None,
                     RF=round(f_.Rc.mean(), 3) if len(f_) else None, RB=round(b_.Rc.mean(), 3) if len(b_) else None,
                     mdd=round(max_dd(x.Rc.values), 1), nF=len(f_), nB=len(b_))
            note = "50건 미만 (참고만)" if n < 50 else ""
            if lab == "+대브로" and daebro is None:
                note = "대브로 원문 미확인 — 계산 안 함"
            rows.append({**s, "note": note})
            md.append(f"| {tf if tf < 60 else str(tf // 60) + 'h'}{'m' if tf < 60 else ''} | {lab} | {n} | {s['win']} | {s['R']} | "
                      f"{s['RF']} ({len(f_)}) | {s['RB']} ({len(b_)}) | {s['mdd']} | {note} |")
    md.append("\n앞R·뒤R 괄호 = 건수. 앞/뒤 절반 = 2023-06-26 기준. 기준(+0.15R)은 이번 분석엔 적용하지 않고 표시만.")
    open(os.path.join(ROOT, "overlap_summary.md"), "w").write("\n".join(md) + "\n")
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, "overlap_summary.csv"), index=False)
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1])
