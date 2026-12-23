"""★/★★ 집계: ★ = 쿠박스 체결 + 개밥 ABC 겹침, ★★ = ★ + 같은 방향 중브로 또는 대브로.
신호 인정: 첫 체결 봉 k의 직전 3봉(k-3..k-1, 체결 전에 마감된 봉)에 뜬 신호만.
중브로·대브로 = TM 완브로 (재구현) v5 규칙 (중브로는 원본 42/42 일치 기록, 대브로는 원본 2건에 맞춘 가설).
입력: results/overlap_<tf>_tags.csv (sim/overlap.py), 봉 CSV. 기준값 변경 없음.
사용: python3 sim/star_brother.py <데이터 폴더>  → results/star_brother.md
"""
import math, os, sys
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
F = {15: "15m", 60: "1h", 240: "4h"}

def rsi(c, n=14):
    d = np.diff(c, prepend=c[0])
    up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn)).values

def brothers(B):
    o, c, v = B.o.values, B.c.values, B.v.values
    r = rsi(c); r1 = np.roll(r, 1); r1[0] = np.nan
    o1 = np.roll(o, 1)
    bb = (r1 < 30) & (c > o); bs = (r1 > 70) & (c < o)
    moon = np.where(bb & (c > o1) & ~np.roll(bb, 1), 1, np.where(bs & (c < o1) & ~np.roll(bs, 1), -1, 0))
    vr = v / pd.Series(v).rolling(20).mean().shift(1).values
    dae = np.where((c > o) & (vr >= 6) & (r1 < 35), 1, np.where((c < o) & (vr >= 6) & (r1 > 65), -1, 0))
    return moon, dae

def ci(x):
    m = x.mean(); se = x.std(ddof=1) / math.sqrt(len(x)) if len(x) > 1 else float("nan")
    return m, m - 1.96 * se, m + 1.96 * se

def main(ddir):
    md = ["# ★/★★ (쿠박스 × 개밥 × 중브로/대브로), 7년\n", __doc__.split("\n", 1)[1].split("사용:")[0],
          "## 1. ★★ 건수\n", "| TF | ★ 건수 | ★★ 합계 | 중브로로 | 대브로로 | 둘 다 |", "|---|---|---|---|---|---|"]
    res = {}
    for tf, f in F.items():
        B = pd.read_csv(os.path.join(ddir, f"BTC_{f}.csv"))
        moon, dae = brothers(B)
        g = pd.read_csv(os.path.join(ROOT, f"overlap_{tf}_tags.csv"))
        k = np.searchsorted(B.t.values, g.t.values.astype(np.int64))
        d = np.where(g.dir.values == "롱", 1, -1)
        win = lambda s: np.array([bool(np.any(s[max(0, kk - 3):kk] == dd)) for kk, dd in zip(k, d)])
        g["moon"], g["dae"] = win(moon), win(dae)
        g["s1"] = g.abc; g["s2"] = g.abc & (g.moon | g.dae)
        res[tf] = (g, B, dae)
        s1 = g[g.s1]
        md.append(f"| {f} | {len(s1)} | {int(g.s2.sum())} | {int((s1.moon).sum())} | {int((s1.dae).sum())} | {int((s1.moon & s1.dae).sum())} |")
    md += ["\n## 2. 100건 이상 TF: 겹침 없음 / ★ / ★★ (R = 수수료 0.04% 포함, tpAfterFill)\n",
           "| TF | 구분 | 건수 | 승률% | 평균R | 95% 신뢰구간 |", "|---|---|---|---|---|---|"]
    for tf, (g, B, dae) in res.items():
        f = F[tf]
        for lab, m in [("겹침 없음", ~g.abc), ("★", g.s1), ("★★", g.s2)]:
            x = g[m].R
            if lab == "★★" and len(x) < 100:
                md.append(f"| {f} | ★★ | {len(x)} | — | — | 100건 미만 → 계산 안 함 |"); continue
            if len(x) < 100 and lab != "겹침 없음":
                md.append(f"| {f} | {lab} | {len(x)} | — | — | 100건 미만 → 계산 안 함 |"); continue
            mm, lo, hi = ci(x)
            md.append(f"| {f} | {lab} | {len(x)} | {(x > 0).mean() * 100:.1f} | {mm:+.3f} | {lo:+.3f} ~ {hi:+.3f} |")
    g, B, dae = res[60]
    yrs = pd.to_datetime(B.t.values[dae != 0], unit="ms").year
    dirs = dae[dae != 0]
    yc = pd.DataFrame({"y": yrs, "d": dirs}).groupby("y").d.agg(매수=lambda s: (s == 1).sum(), 매도=lambda s: (s == -1).sum())
    md += ["\n## 3. 대브로(TM 가설) 1시간 연도별 건수\n", "| 연도 | 매수 | 매도 | 합계 |", "|---|---|---|---|"]
    for y in range(2020, 2027):
        b_ = int(yc.loc[y, "매수"]) if y in yc.index else 0; s_ = int(yc.loc[y, "매도"]) if y in yc.index else 0
        md.append(f"| {y} | {b_} | {s_} | {b_ + s_} |")
    md.append(f"| 합계 | {int((dirs == 1).sum())} | {int((dirs == -1).sum())} | {len(dirs)} |")
    open(os.path.join(ROOT, "star_brother.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))

if __name__ == "__main__":
    main(sys.argv[1])
