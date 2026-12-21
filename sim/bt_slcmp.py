"""쿠박스 BEST 손절 방식 비교 (bt_best.py 결과의 진입 신호를 그대로 쓰고 청산만 다시 계산).

사용: python3 sim/bt_slcmp.py <tf> <bars.csv>
입력: results/bt_best_<tf>_trades.csv   출력: results/bt_slcmp_<tf>.csv (트레이드 × 손절 방식)

규칙 (모든 손절 방식에 같은 엔진):
- 진입 신호 = BEST 모델의 첫 체결 봉. 진입 단계 = 박스 e1(1/3) → e2(1/3) → e3(1/3) 지정가.
- 손절: 'ind' = 지표 SL(sl0) / 'f0.5'~'f3' = 첫 진입가 e1에서 x% 반대쪽 하나(전 물량, 그 너머 단계는 체결 안 됨)
  / 'p1'·'p1.5' = 분할 체결가마다 따로 x% (개밥 비교와 같은 방식; 지표 SL을 넘으면 남은 진입 단계 취소).
- 목표: 진입 시점의 TP1·TP2 (이후 지표가 목표를 옮기는 것은 반영하지 않음 = 미래 정보 없음).
- TP1 도달: 체결 물량의 30% 익절, 손절을 평단(본절)으로, 남은 진입 단계는 취소. 이후 TP2 또는 본절.
- 같은 봉: 손절 먼저. 첫 체결 봉에서는 목표 판정 안 함(봉 안 순서를 모름).
- 수수료 0.04% (진입·청산 각각). R = 손익 / 체결 물량의 그 방식 손절까지 위험.
- pct = 손익 / e1 × 100 (계획 물량 3단계 전체 = 1 단위 기준 수익률 %).
- 모델의 onePos(한 번에 한 포지션) 상호작용은 반영 안 함: 진입 신호 목록은 지표 SL 기준 모델 실행에서 나온 것.
"""
import csv, os, sys, bisect

FEE = 0.0004
TP1_FRAC = 0.30
MODES = [("ind", None, 0), ("f0.5", 0.5, 0), ("f1", 1.0, 0), ("f2", 2.0, 0), ("f3", 3.0, 0), ("p1", 1.0, 1), ("p1.5", 1.5, 1)]
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def sim_exit(d, i0, lv, stops, tp1, tp2, T, H, L, C, hard):
    """stops: 단계별 손절가 3개. hard: 이 가격을 넘으면 남은 진입 단계 취소(지표 SL)."""
    n = len(T)
    tr = [dict(p=p, st=st, w=1 / 3, s="pend") for p, st in zip(lv, stops)]
    pnl = 0.0; stage = 0; i = i0
    end, endT = "데이터 끝", T[-1]
    def cl(t, px, frac=1.0):
        q = t["w"] * frac; t["w"] -= q
        return q * ((px - t["p"]) * d - FEE * px)
    while i < n:
        h, l = H[i], L[i]
        hit = (lambda px: l <= px) if d == 1 else (lambda px: h >= px)
        rev = (lambda px: h >= px) if d == 1 else (lambda px: l <= px)
        if stage == 0:
            for t in tr:  # 순서대로 체결, 손절선 너머 단계는 체결 안 함
                if t["s"] != "pend":
                    continue
                beyond = any(o["s"] in ("open", "closed") and ((t["p"] <= o["st"]) if d == 1 else (t["p"] >= o["st"])) for o in tr if o["st"] == t["st"] and o is not t) or ((t["p"] <= hard) if d == 1 else (t["p"] >= hard))
                if beyond or not hit(t["p"]):
                    break
                t["s"] = "open"; pnl -= FEE * t["p"] / 3
            past = hit(hard)
            for t in tr:
                if t["s"] == "open" and hit(t["st"]):
                    pnl += cl(t, t["st"]); t["s"] = "closed"
                if past and t["s"] == "pend":
                    t["s"] = "cancel"
            opn = [t for t in tr if t["s"] == "open"]; pend = [t for t in tr if t["s"] == "pend"]
            if not opn and not pend:
                end, endT = "손절", T[i]; break
            if opn and i > i0:
                if tp2 is not None and rev(tp2):
                    for t in opn: pnl += cl(t, tp2); t["s"] = "closed"
                    end, endT = "TP2", T[i]; break
                if rev(tp1):
                    for t in opn: pnl += cl(t, tp1, TP1_FRAC)
                    be = sum(t["p"] for t in opn) / len(opn)
                    for t in opn: t["st"] = be
                    for t in pend: t["s"] = "cancel"
                    stage = 1
        else:
            opn = [t for t in tr if t["s"] == "open"]
            if hit(opn[0]["st"]):
                for t in opn: pnl += cl(t, t["st"]); t["s"] = "closed"
                end, endT = "TP1→본절", T[i]; break
            if tp2 is not None and rev(tp2):
                for t in opn: pnl += cl(t, tp2); t["s"] = "closed"
                end, endT = "TP1→TP2", T[i]; break
        i += 1
    else:
        for t in tr:
            if t["s"] == "open": pnl += cl(t, C[-1])
    filled = [t for t in tr if t["s"] in ("open", "closed")]
    if not filled:
        return None
    risk = sum(abs(t["p"] - st) for t, st in zip(tr, stops) if t in filled) / 3
    return dict(fills=len(filled), end=end, endT=endT, R=pnl / risk if risk > 0 else 0.0, pct=pnl / lv[0] * 100)


def main(tf, path):
    T, H, L, C = [], [], [], []
    with open(path) as f:
        r = csv.reader(f); next(r)
        for x in r:
            T.append(int(x[0])); H.append(float(x[2])); L.append(float(x[3])); C.append(float(x[4]))
    trades = list(csv.DictReader(open(os.path.join(ROOT, "results", f"bt_best_{tf}_trades.csv"))))
    out = []
    for k, t in enumerate(trades):
        i0 = bisect.bisect_left(T, int(float(t["t"])))
        d = 1 if t["dir"] == "롱" else -1
        lv = [float(t["e1"]), float(t["e2"]), float(t["e3"])]
        tp1 = float(t["tp1_0"]); tp2 = float(t["tp2_0"]) if t["tp2_0"] else None
        sl0 = float(t["sl0"])
        for name, x, per in MODES:
            if x is None:
                stops = [sl0] * 3
            elif per:
                stops = [p * (1 - d * x / 100) for p in lv]
            else:
                stops = [lv[0] * (1 - d * x / 100)] * 3
            sl = stops[0]
            res = sim_exit(d, i0, lv, stops, tp1, tp2, T, H, L, C, sl0 if per or x is None else stops[0])
            if res is None:
                continue
            out.append(dict(id=k, t=t["t"], dir=t["dir"], kind=t["kind"], star=t["star"], lossPct=t["lossPct"], mode=name,
                            slPct=round(abs(lv[0] - sl) / lv[0] * 100, 4), **{kk: (round(v, 4) if isinstance(v, float) else v) for kk, v in res.items()}))
    p = os.path.join(ROOT, "results", f"bt_slcmp_{tf}.csv")
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0].keys())); w.writeheader(); w.writerows(out)
    print(tf, "rows", len(out), "->", p, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
