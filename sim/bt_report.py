"""bt_best.py / bt_slcmp.py 결과 요약 → results/bt_best_summary.md (+ 표 CSV)."""
import os
import numpy as np, pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
TFS = [("1", "1분"), ("5", "5분"), ("15", "15분"), ("60", "1시간"), ("240", "4시간")]
T0, T1 = 1577836800000, 1797811140000  # 데이터 범위 2020-01-01 ~ 2026-12-20
MID = (T0 + T1) / 2
LOSSB = [(0, 0.5, "0.25~0.5%"), (0.5, 1, "0.5~1%"), (1, 2, "1~2%"), (2, 99, "2%+")]
MODEN = {"ind": "① 지표 SL", "f0.5": "고정 0.5%", "f1": "고정 1%", "f2": "고정 2%", "f3": "고정 3%", "p1": "분할별 1%", "p1.5": "분할별 1.5%"}


def st(g, col="R"):
    if len(g) == 0:
        return [0, None, None]
    return [len(g), round((g[col] > 0).mean() * 100, 1), round(g[col].mean(), 3)]


def halves(g, col="R"):
    f, b = g[g.t < MID], g[g.t >= MID]
    return [len(f), round(f[col].mean(), 3) if len(f) else None, len(b), round(b[col].mean(), 3) if len(b) else None]


def md(df):
    cols = list(df.columns)
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for r in df.itertuples(index=False):
        s += "| " + " | ".join("" if (v is None or (isinstance(v, float) and np.isnan(v))) else str(v) for v in r) + " |\n"
    return s


def main():
    out = ["# 쿠박스 BEST 장기 백테스트 (BTCUSDT 무기한 2020-01-01 ~ 2026-12-20)\n",
           "규칙은 sim/bt_best.py·sim/bt_slcmp.py 머리말 참고. 승 = R>0(수수료 포함). 앞/뒤 절반 = 데이터 기간 중간(2023-06-26) 기준.\n"]
    A, B, C = [], [], []
    for tf, nm in TFS:
        p = os.path.join(ROOT, f"bt_best_{tf}_trades.csv")
        if not os.path.exists(p):
            continue
        d = pd.read_csv(p)
        d["lossB"] = pd.cut(d.lossPct, [x[0] for x in LOSSB] + [99], labels=[x[2] for x in LOSSB], right=False)
        A.append([nm, "전체"] + st(d) + halves(d) + [int(d.fillBarTp.sum())])
        for k, g in d.groupby("kind"):
            A.append([nm, f"종류 {k}"] + st(g) + halves(g) + [int(g.fillBarTp.sum())])
        for k, g in d.groupby("star"):
            A.append([nm, "★ 있음" if k else "★ 없음"] + st(g) + halves(g) + [int(g.fillBarTp.sum())])
        for k, g in d.groupby("lossB", observed=True):
            A.append([nm, f"로스 {k}"] + st(g) + halves(g) + [int(g.fillBarTp.sum())])
        p2 = os.path.join(ROOT, f"bt_slcmp_{tf}.csv")
        if os.path.exists(p2):
            s = pd.read_csv(p2)
            fr = {}
            for m in MODEN:
                g = s[s["mode"] == m]
                if len(g) == 0:
                    continue
                n, w, r = st(g)
                pf = g[g.t < MID].pct.mean(); pb = g[g.t >= MID].pct.mean()
                fr[m] = (pf, pb)
                B.append([nm, MODEN[m], n, w, r, round(g.pct.mean(), 4), round(g.pct.sum(), 1), round(pf, 4), round(pb, 4)])
            if fr:
                best_f = max(fr, key=lambda m: fr[m][0])
                rank_b = sorted(fr, key=lambda m: -fr[m][1]).index(best_f) + 1
                C.append([nm, MODEN[best_f], round(fr[best_f][0], 4), round(fr[best_f][1], 4), f"{rank_b}/{len(fr)}",
                          round(fr["ind"][1], 4), "유지" if fr[best_f][1] > fr["ind"][1] and fr[best_f][1] > 0 else "유지 안 됨"])
    if A:
        a = pd.DataFrame(A, columns=["TF", "분류", "건수", "승률%", "평균R", "앞건수", "앞R", "뒤건수", "뒤R", "체결봉익절"])
        a.to_csv(os.path.join(ROOT, "bt_best_summary_model.csv"), index=False)
        out += ["\n## 1. 모델 그대로 (지표 SL, cuong.py 청산)\n", "체결봉익절 = 첫 체결 봉에서 TP1/TP2 판정이 난 건(봉 안 순서 모름 → 낙관 가능성).\n\n", md(a)]
    if B:
        b = pd.DataFrame(B, columns=["TF", "손절", "건수", "승률%", "평균R(각 방식 손절 거리)", "건당%손익", "합계%", "앞 건당%", "뒤 건당%"])
        b.to_csv(os.path.join(ROOT, "bt_best_summary_slcmp.csv"), index=False)
        out += ["\n## 2. 손절 방식 비교 (같은 진입 신호, 청산 엔진 재계산)\n",
                "% 손익 = 계획 물량(3단계 전체) 대비. 방식마다 손절 거리가 달라서 최종 비교는 % 손익.\n\n", md(b)]
    if C:
        c = pd.DataFrame(C, columns=["TF", "앞 절반 최고 방식", "앞 건당%", "뒤 건당%", "뒤 절반 순위", "① 지표 SL 뒤 건당%", "판정"])
        c.to_csv(os.path.join(ROOT, "bt_best_summary_oos.csv"), index=False)
        out += ["\n## 3. 과적합 점검: 앞 절반에서 고른 방식이 뒤 절반에서도 나은가\n",
                "판정 '유지' = 뒤 절반 건당% 가 플러스이고 ① 지표 SL보다 높음.\n\n", md(c)]
    open(os.path.join(ROOT, "bt_best_summary.md"), "w").write("".join(out))
    print("".join(out))


if __name__ == "__main__":
    main()
