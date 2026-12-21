"""쿠박스 BEST 모델 장기 백테스트 (2020-01 ~ 2026-12, BTCUSDT 무기한).

사용: python3 sim/bt_best.py <tf> <bars.csv>   (tf = 1, 5, 15, 60, 240)
     XCFG='{"showFast": false}' TAG=_nofast ... → 설정 덮어쓰기, 출력 bt_best_nofast_<tf>_trades.csv
출력: results/bt_best_<tf>_trades.csv

모델: sim/startexp.py BEST 그대로 (박스 생성·체결·종료는 cuong.py 규칙).
손익 계산 (cuong.py에는 손익이 없어서 여기서 계산):
- 체결: 박스 상단(1/3) → 중간(1/3) → 하단(1/3), 각 단계 가격에 지정가 체결.
- TP1 도달: 그때 체결된 물량의 30% 익절(지표 라벨 '권장 익절 30%'), 손절은 평단으로 이동(모델 규칙).
- 종료: 손절(처음 SL 또는 TP1 뒤 평단) / TP2 / 데이터 끝(마지막 종가).
- 같은 봉 손절·목표 충돌: 모델이 이미 손절을 먼저 판정(cuong.py f_step: stopHit 먼저).
- 수수료: 진입·청산 각 0.04% (체결 금액 기준).
- R = 손익 / 체결된 물량의 처음 SL까지 위험 합계 (체결 물량 전부 처음 SL에 손절되면 -1R).
"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cuong import Sim
import startexp

FEE = 0.0004
TP1_FRAC = 0.30


def main(tf, path):
    tfm = float(tf)
    sim = Sim(startexp.BEST, tfm)
    if sim.cfg.get("tpAfterFill"):
        import numpy as np, pandas as pd
        m = pd.read_csv(os.environ["M1"], usecols=[0, 2, 3])
        mt, mh, ml = m.iloc[:, 0].values.astype(np.int64), m.iloc[:, 1].values, m.iloc[:, 2].values
        def sub(t, tf):
            i0, i1 = np.searchsorted(mt, t), np.searchsorted(mt, t + int(tf * 60000))
            return mh[i0:i1], ml[i0:i1]
        sim.sub = sub
    log = {}  # id(box) -> event list

    orig = sim.f_step

    def f_step(s):
        if s is None or s.done:
            return orig(s)
        f0, tp0, bi = s.fills, s.tp1Hit, sim.bi
        orig(s)
        if s.fills == f0 and s.tp1Hit == tp0 and not (s.done and s.fills > 0):
            return
        ev = log.setdefault(id(s), [])
        if s.fills > f0:
            lv = (s.z1, s.mid, s.z2)
            for k in range(f0, s.fills):
                ev.append(("fill", sim.t, lv[k], s.tp1, s.tp2))
        if s.tp1Hit and not tp0:
            ev.append(("tp1", sim.t, s.tp1))
        if s.done and s.fills > 0:
            ev.append(("end", sim.t, s.endTxt, s.sl, s.tp2))

    sim.f_step = f_step
    rows = []
    last = None
    with open(path) as f:
        r = csv.reader(f); next(r)
        for n, x in enumerate(r):
            b = (int(x[0]), float(x[1]), float(x[2]), float(x[3]), float(x[4]))
            sim.step(*b)
            last = b
            if n % 20000 == 0:
                sim.boxes.clear()  # 추적용 목록만 비움 (모델 동작과 무관)
                for s in sim.ended:
                    rows.append(trade(s, log.pop(id(s), [])))
                sim.ended.clear()
    for s in sim.ended:
        rows.append(trade(s, log.pop(id(s), [])))
    # 데이터 끝에 열려 있는 포지션
    for s in [b for b in sim.act if b is not None] + sim.pool:
        if s.fills > 0 and not s.done and id(s) in log:
            ev = log.pop(id(s)) + [("end", last[0], "데이터 끝", None, last[4])]
            rows.append(trade(s, ev, close=last[4]))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", f"bt_best{os.environ.get('TAG', '')}_{tf}_trades.csv")
    keys = list(rows[0].keys()) if rows else []
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    print(tf, "trades", len(rows), "->", out, flush=True)


def trade(s, ev, close=None):
    d = s.dir
    units = []          # 남은 물량 [(진입가, 비중)]
    filled = []
    pnl = 0.0
    tp1T = None
    fillBarTp = False
    firstT = None
    tp1_0 = tp2_0 = None
    endTxt, endT = "", None
    for e in ev:
        if e[0] == "fill":
            units.append([e[2], 1 / 3]); filled.append(e[2])
            pnl -= FEE * e[2] / 3
            if firstT is None:
                firstT, tp1_0, tp2_0 = e[1], e[3], e[4]
        elif e[0] == "tp1":
            tp1T = e[1]
            if e[1] == firstT:
                fillBarTp = True
            for u in units:
                q = u[1] * TP1_FRAC
                pnl += q * ((e[2] - u[0]) * d - FEE * e[2])
                u[1] -= q
        elif e[0] == "end":
            endT, endTxt = e[1], e[2]
            if endTxt == "데이터 끝":
                px = close
            elif endTxt.endswith("TP2 익절 완료"):
                px = e[4]
                if endT == firstT:
                    fillBarTp = True
            else:
                px = e[3]  # 손절 / 본절: 그때의 SL
            for u in units:
                pnl += u[1] * ((px - u[0]) * d - FEE * px)
                u[1] = 0
    risk = sum(abs(p - s.sl0) for p in filled) / 3
    R = pnl / risk if risk > 0 else 0.0
    kind = "ext" if getattr(s, "ext", False) else "fast" if s.fast else "일반"
    return dict(t=firstT, endT=endT, dir="롱" if d == 1 else "숏", kind=kind, lvl=s.lvl, star=int(s.stars > 0), stars=s.stars,
                lossPct=round(s.lossPct(), 4), top=round(s.top, 1), bot=round(s.bot, 1), sl0=round(s.sl0, 1),
                tp1=round(s.tp1, 1), tp2=round(s.tp2, 1), e1=round(s.z1, 2), e2=round(s.mid, 2), e3=round(s.z2, 2),
                tp1_0=round(tp1_0, 2) if tp1_0 else None, tp2_0=round(tp2_0, 2) if tp2_0 else None, fills=len(filled), tp1Hit=int(tp1T is not None),
                end=endTxt, ambStop=int(getattr(s, 'ambStop', False)), fillBarTp=int(fillBarTp), R=round(R, 4), sl0x=s.sl0,
                ev=json.dumps(ev, ensure_ascii=False) if os.environ.get("EV") else "")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
