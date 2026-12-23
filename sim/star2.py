"""★★ (새 정의, 2026-12-23 고정) 검증.

규칙 (고정, 다른 값 시험 금지)
- ★ = 쿠박스 체결(startexp.BEST + tpAfterFill) + 개밥 ABC 겹침(sim/overlap.py abc_state, v4.2).
- 일봉 방향 = 첫 체결 봉 시작 시각에 이미 마감된 마지막 UTC 일봉의 종가 vs 그 28개 일봉 전 종가. 높으면 롱(+1), 낮으면 숏(-1), 같으면 0.
- ★★ = ★ 이고 박스 방향 == 일봉 방향. ★ 방향 반대 = ★ 이고 박스 방향 == −일봉 방향. (일봉 방향 0이면 둘 다 아님)
- 겹침 없음 = 쿠박스 체결 중 개밥 겹침이 아닌 거래.
- R = 수수료 0.04%만 반영(진입·청산), tpAfterFill.
- 1단계(BTC 기존 데이터, 15분·1시간): 거래 단위 95% 신뢰구간.
- 2단계(새 코인 5개, 15분·1시간, 결과와 상관없이 한 번만): ETHUSDT, XRPUSDT, LTCUSDT, BCHUSDT, LINKUSDT
  (BINANCE USDT-M 무기한, 2020-01-01 ~ 2026-12-20 데이터가 다 있는 큰 코인 순. BNB·ADA는 2020-01 데이터가 없어 제외).
  신뢰구간은 날짜(첫 체결 UTC 날짜) 단위 클러스터 부트스트랩 5,000회, 시드 20261223.
- 합격 기준: 새 코인 합계(5개 × 15분·1시간)에서 ★★ ≥ 100건, ★★ 평균 R의 95% CI 하한 > 0,
  (★★ − ★ 방향 반대) 평균 R 차이의 95% CI 하한 > 0. 못 넘으면 별 두 개 종료. 스크립트 저장 안 함.

사용: python3 sim/star2.py btc <데이터 폴더>            → results/star2_btc.md
      python3 sim/star2.py coins <코인 데이터 폴더>      → results/star2_coins.md (데이터 받기 + 모델 실행 포함)
"""
import math, os, subprocess, sys, io, zipfile
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, "..", "results")
COINS = ["ETHUSDT", "XRPUSDT", "LTCUSDT", "BCHUSDT", "LINKUSDT"]
TFS = {15: "15m", 60: "1h"}
LOOK = 28
DAY = 86400000
SEED, NBOOT = 20261223, 5000


def daily_dir(D, t):
    """D: 일봉(t,c). t: 첫 체결 봉 시작 시각 배열 → +1/-1/0."""
    dt_, dc = D.t.values.astype(np.int64), D.c.values.astype(float)
    j = np.searchsorted(dt_ + DAY, t, side="right") - 1  # 마감 시각 <= t 인 마지막 일봉
    out = np.zeros(len(t), int)
    ok = j - LOOK >= 0
    out[ok] = np.sign(dc[j[ok]] - dc[j[ok] - LOOK]).astype(int)
    return out


def classify(g, D):
    d = np.where(g.dir.values == "롱", 1, -1)
    dd = daily_dir(D, g.t.values.astype(np.int64))
    g = g.copy()
    g["grp"] = np.where(~g.abc, "겹침 없음", np.where(dd == d, "★★", np.where(dd == -d, "★ 방향 반대", "★ 방향 없음")))
    g["day"] = (g.t.values.astype(np.int64) // DAY)
    return g


def ci_trade(x):
    m = x.mean(); se = x.std(ddof=1) / math.sqrt(len(x)) if len(x) > 1 else float("nan")
    return m, m - 1.96 * se, m + 1.96 * se


def boot_day(g, groups, rng):
    """날짜 클러스터 부트스트랩: groups의 평균과 (첫 − 둘째) 차이."""
    days = np.unique(g.day.values)
    idx = {dd: i for i, dd in enumerate(days)}
    gi = np.array([idx[x] for x in g.day.values])
    S = np.zeros((len(groups), len(days))); N = np.zeros((len(groups), len(days)))
    for k, gr in enumerate(groups):
        m = g.grp.values == gr
        np.add.at(S[k], gi[m], g.R.values[m]); np.add.at(N[k], gi[m], 1)
    W = rng.multinomial(len(days), np.full(len(days), 1 / len(days)), size=NBOOT)  # 날짜 재추출 횟수
    means = (W @ S.T) / np.maximum(W @ N.T, 1)
    return means


def table(g, tag, rng=None):
    rows = []
    for side in ["전체", "롱", "숏"]:
        x = g if side == "전체" else g[g.dir == side]
        boots = boot_day(x, ["겹침 없음", "★ 방향 반대", "★★"], rng) if rng is not None else None
        for k, gr in enumerate(["겹침 없음", "★ 방향 반대", "★★"]):
            y = x[x.grp == gr].R
            if len(y) == 0:
                rows.append(f"| {tag} | {side} | {gr} | 0 | — | — | — |"); continue
            if rng is None:
                m, lo, hi = ci_trade(y)
            else:
                m = y.mean(); lo, hi = np.percentile(boots[:, k], [2.5, 97.5])
            rows.append(f"| {tag} | {side} | {gr} | {len(y)} | {(y > 0).mean() * 100:.1f} | {m:+.3f} | {lo:+.3f} ~ {hi:+.3f} |")
        if rng is not None and len(x[x.grp == "★★"]) and len(x[x.grp == "★ 방향 반대"]):
            dif = boots[:, 2] - boots[:, 1]
            dm = x[x.grp == "★★"].R.mean() - x[x.grp == "★ 방향 반대"].R.mean()
            lo, hi = np.percentile(dif, [2.5, 97.5])
            rows.append(f"| {tag} | {side} | ★★ − ★ 방향 반대 | | | {dm:+.3f} | {lo:+.3f} ~ {hi:+.3f} |")
    return rows


HDR = ["| 대상 | 방향 | 구분 | 건수 | 승률% | 평균R | 95% 신뢰구간 |", "|---|---|---|---|---|---|---|"]


def btc(ddir):
    D = pd.read_csv(os.path.join(ddir, "BTC_1d.csv"))
    md = ["# ★★ = ★ + 일봉 28일 방향 일치 — 1단계 BTC (기존 데이터)\n", "규칙: sim/star2.py 머리말 (12-23 고정). 거래 단위 95% 신뢰구간.\n"] + HDR
    for tf, f in TFS.items():
        g = classify(pd.read_csv(os.path.join(ROOT, f"overlap_{tf}_tags.csv")), D)
        md += table(g, f"BTC {f}")
        md.append(f"| BTC {f} | | (★ 방향 없음) | {int((g.grp == '★ 방향 없음').sum())} | | | |")
    open(os.path.join(ROOT, "star2_btc.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


def fetch(url):
    r = subprocess.run(["curl", "-sf", url], capture_output=True)
    return r.stdout if r.returncode == 0 and r.stdout else None


def download(sym, iv, path):
    if os.path.exists(path):
        return
    base = "https://data.binance.vision/data/futures/um"
    parts = []
    for y in range(2020, 2027):
        for m in range(1, 13):
            if (y, m) == (2026, 12):
                break
            z = fetch(f"{base}/monthly/klines/{sym}/{iv}/{sym}-{iv}-{y}-{m:02d}.zip")
            if z: parts.append(z)
    for d in range(1, 21):
        z = fetch(f"{base}/daily/klines/{sym}/{iv}/{sym}-{iv}-2026-12-{d:02d}.zip")
        if z: parts.append(z)
    rows = []
    for z in parts:
        with zipfile.ZipFile(io.BytesIO(z)) as f:
            d = pd.read_csv(io.BytesIO(f.read(f.namelist()[0])), header=None, usecols=range(6))
        if not str(d.iloc[0, 0]).isdigit():
            d = d.iloc[1:]
        d.columns = list("tohlcv"); rows.append(d)
    a = pd.concat(rows).astype({"t": "int64"}).drop_duplicates("t").sort_values("t")
    a.to_csv(path, index=False)


def coin_trades(sym, ddir):
    from overlap import abc_state
    out = []
    p = {iv: os.path.join(ddir, f"{sym}_{iv}.csv") for iv in ["1m", "15m", "1h", "1d"]}
    for iv, path in p.items():
        download(sym, iv, path)
    D = pd.read_csv(p["1d"])
    for tf, iv in TFS.items():
        tag = f"_s2_{sym}"
        env = dict(os.environ, M1=p["1m"], EV="", XCFG='{"tpAfterFill": true}', TAG=tag)
        subprocess.run([sys.executable, os.path.join(HERE, "bt_best.py"), str(tf), p[iv]], env=env, check=True, capture_output=True)
        src = os.path.join(ROOT, f"bt_best{tag}_{tf}_trades.csv")
        g = pd.read_csv(src); os.remove(src)
        g = g[g.t.notna()].copy()
        B = pd.read_csv(p[iv]); t, o, h, l, c = (B[k].values for k in "tohlc")
        S, Z1, Z2 = abc_state(o, h, l, c)
        k = np.maximum(np.searchsorted(t, g.t.values.astype(np.int64)) - 1, 0)
        d = np.where(g.dir.values == "롱", 1, -1)
        lo, hi = np.minimum(Z1[k], Z2[k]), np.maximum(Z1[k], Z2[k])
        g["abc"] = (S[k] == d) & (g.bot.values <= hi) & (g.top.values >= lo)
        g = classify(g, D); g["sym"] = sym; g["tf"] = tf
        out.append(g[["sym", "tf", "t", "dir", "abc", "grp", "day", "R"]])
    os.remove(p["1m"])  # 1분봉은 용량이 커서 지움
    return pd.concat(out)


def coins(ddir):
    os.makedirs(ddir, exist_ok=True)
    allg = pd.concat([coin_trades(s, ddir) for s in COINS])
    allg.to_csv(os.path.join(ROOT, "star2_coins_trades.csv"), index=False)
    rng = np.random.default_rng(SEED)
    md = ["# ★★ = ★ + 일봉 28일 방향 일치 — 2단계 새 코인 5개 (한 번만)\n",
          f"코인: {', '.join(COINS)} · 15분·1시간 · 날짜 클러스터 부트스트랩 {NBOOT}회. 규칙: sim/star2.py 머리말.\n"] + HDR
    md += table(allg, "합계", rng)
    for s in COINS:
        md += table(allg[allg.sym == s], s, rng)
    a = allg[allg.grp == "★★"]
    boots = boot_day(allg, ["★ 방향 반대", "★★"], np.random.default_rng(SEED))
    lo1 = np.percentile(boots[:, 1], 2.5); lo2 = np.percentile(boots[:, 1] - boots[:, 0], 2.5)
    ok = len(a) >= 100 and lo1 > 0 and lo2 > 0
    md.append(f"\n**합격 판정**: ★★ {len(a)}건 (≥100: {'예' if len(a) >= 100 else '아니오'}), ★★ 평균R CI 하한 {lo1:+.3f} (>0: {'예' if lo1 > 0 else '아니오'}), "
              f"차이 CI 하한 {lo2:+.3f} (>0: {'예' if lo2 > 0 else '아니오'}) → **{'합격' if ok else '불합격 — 별 두 개 종료'}**")
    open(os.path.join(ROOT, "star2_coins.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    {"btc": btc, "coins": coins}[sys.argv[1]](sys.argv[2])
