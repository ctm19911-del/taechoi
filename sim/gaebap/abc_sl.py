"""개밥 콜 + ABC 레벨 v4.2 — ABC 자동 레벨 백테스트, 손절 방식 비교.

사용: python3 sim/gaebap/abc_sl.py <data_dir>   (data_dir에 BTC_15m/1h/4h/1d.csv: t,o,h,l,c,v)
셋업: v4.2 원문 그대로 (지그재그 2%, ABC 패턴, B 이탈 무효, 1.0 도달 봉 = 진입 신호, 돈치안55 중간선 필터).
진입: 1.0 / 1.13 / 1.272 지정가 각 1/3.  청산: A에서 체결 물량 절반 익절 → 남은 물량 손절을 평단(본절)으로, 남은 진입 단계 취소 → B 익절.
손절: 'L1.618' = 1.618선 하나 (전 물량) / 'F1' 'F1.5' = 분할 체결가마다 따로 1%·1.5%.
  고정 손절에서는 1.618선 도달 시 아직 안 된 진입 단계만 취소(지표의 셋업 무효 규칙).
같은 봉: 손절 먼저. 진입 봉에서는 A·B 판정 안 함. 수수료 0.04% (진입·청산 각각).
pct = 손익 / 진입1 가격 × 100 (계획 물량 3단계 전체 = 1 기준).
"""
import sys, os, csv
import numpy as np, pandas as pd
FEE = 0.0004; ZZ = 0.02; DON = 55; LV = (1.0, 1.13, 1.272); SLK = 1.618
MODES = [("L1.618", None), ("F1", 1.0), ("F1.5", 1.5)]


def signals(df):
    h, l, c = df.h.values, df.l.values, df.c.values
    hh = pd.Series(h).rolling(DON).max().shift(1).values; ll = pd.Series(l).rolling(DON).min().shift(1).values
    donMid = (hh + ll) / 2
    dirr = 0; extP = None; hiP = h[0]; hiI = 0; loP = l[0]; loI = 0; pvP = []; pvT = []; side = 0; out = []
    for i in range(len(df)):
        newP = False
        if dirr == 0:
            if h[i] > hiP: hiP, hiI = h[i], i
            if l[i] < loP: loP, loI = l[i], i
            if hiP >= loP * (1 + ZZ) and hiI > loI:
                pvP.append(loP); pvT.append(-1); dirr = 1; extP = hiP; newP = True
            elif loP <= hiP * (1 - ZZ) and loI > hiI:
                pvP.append(hiP); pvT.append(1); dirr = -1; extP = loP; newP = True
        elif dirr == 1:
            if h[i] > extP: extP = h[i]
            elif l[i] <= extP * (1 - ZZ):
                pvP.append(extP); pvT.append(1); dirr = -1; extP = l[i]; newP = True
        else:
            if l[i] < extP: extP = l[i]
            elif h[i] >= extP * (1 + ZZ):
                pvP.append(extP); pvT.append(-1); dirr = 1; extP = h[i]; newP = True
        if newP:
            side = 0
            if len(pvP) >= 3:
                p0, a, b = pvP[-3:]; t0, ta, tb = pvT[-3:]
                up = t0 == -1 and ta == 1 and tb == -1 and b > p0
                dn = t0 == 1 and ta == -1 and tb == 1 and b < p0
                if up or dn:
                    side = -1 if up else 1; L = a - p0; A, B = a, b
                    lv = [b + k * L for k in LV]; s16 = b + SLK * L
        elif side != 0:
            if (side == -1 and l[i] < B) or (side == 1 and h[i] > B):
                side = 0
            elif (side == -1 and h[i] >= lv[0]) or (side == 1 and l[i] <= lv[0]):
                don = (c[i] > donMid[i]) if side == -1 else (c[i] < donMid[i])
                out.append(dict(i=i, side=-side * -1 if False else side, lv=lv, s16=s16, A=A, B=B, don=bool(don) and donMid[i] == donMid[i]))
                side = 0
    return out


def simulate(sg, mode_x, h, l, c):
    d = sg["side"]; lv = sg["lv"]; s16 = sg["s16"]; A, B = sg["A"], sg["B"]
    tr = [dict(p=p, st=(s16 if mode_x is None else p * (1 - d * mode_x / 100)), w=1 / 3, state="pend") for p in lv]
    pnl = 0.0; stage = 0; i = sg["i"]; i0 = i; n = len(h)
    hit = lambda px: (l[i] <= px) if d == 1 else (h[i] >= px)
    rev = lambda px: (h[i] >= px) if d == 1 else (l[i] <= px)
    def close(t, px, frac=1.0):
        q = t["w"] * frac
        t["w"] -= q
        return q * ((px - t["p"]) * d - FEE * px)
    while i < n:
        if stage == 0:
            # 진입 (1.618 넘으면 남은 단계 취소; L1.618 모드면 그 자리에서 전부 손절)
            for t in tr:
                if t["state"] == "pend" and hit(t["p"]) and not ((t["p"] <= s16) if d == 1 else (t["p"] >= s16)):
                    t["state"] = "open"; pnl -= FEE * t["p"] / 3
            past16 = hit(s16)
            for t in tr:
                if t["state"] == "open" and hit(t["st"]):
                    pnl += close(t, t["st"]); t["state"] = "closed"
                if past16 and t["state"] == "pend":
                    t["state"] = "cancel"
            opn = [t for t in tr if t["state"] == "open"]
            pend = [t for t in tr if t["state"] == "pend"]
            if not opn and not pend:
                break
            if opn and i > i0 and rev(A):
                for t in opn:
                    pnl += close(t, A, 0.5)
                be = sum(t["p"] for t in tr if t["state"] in ("open", "closed") and t["st"] is not None and t in opn) / len(opn)
                for t in opn: t["st"] = be
                for t in pend: t["state"] = "cancel"
                stage = 1
                if rev(B):
                    for t in opn: pnl += close(t, B); t["state"] = "closed"
                    break
        else:
            opn = [t for t in tr if t["state"] == "open"]
            if not opn: break
            if hit(opn[0]["st"]):
                for t in opn: pnl += close(t, t["st"]); t["state"] = "closed"
                break
            if rev(B):
                for t in opn: pnl += close(t, B); t["state"] = "closed"
                break
        i += 1
    else:
        for t in tr:
            if t["state"] == "open": pnl += close(t, c[-1])
    filled = sum(1 for t in tr if t["state"] in ("open", "closed"))
    if filled == 0: return None
    return dict(pct=pnl / lv[0] * 100, fills=filled)


def main(dd):
    rows = []; allt = []
    for tf in ["15m", "1h", "4h", "1d"]:
        df = pd.read_csv(os.path.join(dd, f"BTC_{tf}.csv"))
        t = df.t.values; mid = (t[0] + t[-1]) / 2
        sgs = [s for s in signals(df) if s["don"]]
        for name, x in MODES:
            res = []
            for s in sgs:
                r = simulate(s, x, df.h.values, df.l.values, df.c.values)
                if r: res.append(dict(tf=tf, mode=name, t=int(t[s["i"]]), half="앞" if t[s["i"]] < mid else "뒤", side=s["side"], **r))
            g = pd.DataFrame(res); allt.append(g)
            f, b = g[g.half == "앞"], g[g.half == "뒤"]
            rows.append([tf, name, len(g), round((g.pct > 0).mean() * 100, 1), round(g.pct.mean(), 3), round(g.pct.sum(), 1),
                         len(f), round(f.pct.mean(), 3), len(b), round(b.pct.mean(), 3)])
    out = pd.DataFrame(rows, columns="TF 손절 건수 승률% 건당%손익 합계% 앞건수 앞건당% 뒤건수 뒤건당%".split())
    print(out.to_string(index=False))
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "results")
    out.to_csv(os.path.join(root, "gaebap_abc_slcmp_summary.csv"), index=False)
    pd.concat(allt).to_csv(os.path.join(root, "gaebap_abc_slcmp_trades.csv"), index=False)


if __name__ == "__main__":
    main(sys.argv[1])
