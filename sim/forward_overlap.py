"""쿠박스 × 개밥 ABC 겹침 포워드 집계 (1시간·4시간). 과거 결과와 섞지 않음.

규칙 고정 (2026-12-23, 사용자 지시): 아래 FROZEN과 이 파일이 쓰는 코드(sim/cuong.py, sim/startexp.py BEST,
sim/bt_best.py, sim/overlap.py abc_state, sim/bt_final.py cost_R)를 바꾸지 않는다. 바꿨다면 새 포워드로 다시 시작.
- 모델: startexp.BEST + tpAfterFill (1분봉 확인).
- 겹침: overlap.abc_state (개밥 v4.2, 지그재그 2%, 진입 구간 1.0~1.272, 같은 방향, 체결 직전 봉 기준).
- 비용: 수수료 0.04%(R), + 손절 슬리피지 0.05% + 펀딩 8h 0.01%(비용후R).
- 집계 대상: 첫 체결 시각 >= START 인 거래만. START 이전 거래는 버림(워밍업만).
- 워밍업: WARM부터 모델을 돌림(고정). 2020년부터 돌린 과거 결과와 같은 거래라는 보장은 없음.
- 저장 재결정 조건: 새 거래가 NEED건(총, 80% 검정력 기준) 쌓이고, 새 거래만으로 계산한 차이(있음 − 없음)의 95% 신뢰구간 하한 > 0.

사용: python3 sim/forward_overlap.py <데이터 폴더>   (BINANCE 무기한 BTCUSDT 1m·1h·4h를 data.binance.vision에서 받아 채움)
출력: results/forward/overlap_<tf>_trades.csv, results/forward/summary.md
"""
import math, os, subprocess, sys, zipfile, io, datetime as dt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.environ.get("FWD_OUT", os.path.join(HERE, "..", "results", "forward"))
FROZEN = dict(START="2026-12-23", WARM="2024-01-01", TFS=(60, 240), CFG='{"tpAfterFill": true}',
              NEED={60: 4338, 240: 4853})  # 과거 차이(1h +0.261R, 4h +0.224R)·표준편차·겹침 비율 12.5%로 계산한 총건수
IV = {1: "1m", 60: "1h", 240: "4h"}
BASE = "https://data.binance.vision/data/futures/um"
ms = lambda s: int(pd.Timestamp(s, tz="UTC").value // 10**6)


def fetch(url):
    r = subprocess.run(["curl", "-sf", url], capture_output=True)
    return r.stdout if r.returncode == 0 and r.stdout else None


def update(ddir, tfm):
    """WARM ~ 어제까지 klines CSV(t,o,h,l,c,v). 월 압축 → 없으면 일 압축."""
    iv = IV[tfm]
    path = os.path.join(ddir, f"fwd_{iv}.csv")
    have = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=list("tohlcv"))
    last = int(have.t.max()) if len(have) else ms(FROZEN["WARM"]) - 1
    today = dt.datetime.now(dt.timezone.utc).date()
    day = max(dt.datetime.fromtimestamp((last + 1) / 1000, dt.timezone.utc).date(), dt.date.fromisoformat(FROZEN["WARM"]))
    parts = []
    while day < today:
        mon_end = (day.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        z = None
        if day.day == 1 and mon_end <= today:
            z = fetch(f"{BASE}/monthly/klines/BTCUSDT/{iv}/BTCUSDT-{iv}-{day:%Y-%m}.zip")
            if z:
                parts.append(z); day = mon_end; continue
        z = fetch(f"{BASE}/daily/klines/BTCUSDT/{iv}/BTCUSDT-{iv}-{day:%Y-%m-%d}.zip")
        if z is None:
            break  # 아직 안 올라온 날 → 다음 실행 때
        parts.append(z); day += dt.timedelta(days=1)
    rows = []
    for z in parts:
        with zipfile.ZipFile(io.BytesIO(z)) as f:
            txt = f.read(f.namelist()[0]).decode()
        d = pd.read_csv(io.StringIO(txt), header=None, usecols=range(6))
        if not str(d.iloc[0, 0]).isdigit():
            d = d.iloc[1:]
        d.columns = list("tohlcv"); rows.append(d.astype({"t": "int64"}))
    if rows:
        have = pd.concat([have] + rows).astype({"t": "int64"}).drop_duplicates("t").sort_values("t")
        have.to_csv(path, index=False)
    return path


def ci(a, b):
    d = a.mean() - b.mean()
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)) if len(a) > 1 and len(b) > 1 else float("nan")
    return d, d - 1.96 * se, d + 1.96 * se


def main(ddir, start=None):
    import bt_final as bf
    from overlap import abc_state
    start = start or FROZEN["START"]
    os.makedirs(OUT, exist_ok=True)
    m1 = update(ddir, 1)
    md = [f"# 쿠박스 × 개밥 겹침 포워드 집계 (첫 체결 >= {start} UTC, 과거 결과와 별도)\n",
          f"갱신: {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC · 규칙 고정은 sim/forward_overlap.py 머리말 참고.\n",
          "| TF | 겹침 있음 건수 | 없음 건수 | 있음 평균R | 없음 평균R | 차이 R (95% 신뢰구간) | 차이 비용후R (95% 신뢰구간) | 필요 총건수 대비 | 재결정 조건 |",
          "|---|---|---|---|---|---|---|---|---|"]
    for tf in FROZEN["TFS"]:
        bars = update(ddir, tf)
        env = dict(os.environ, M1=m1, EV="1", XCFG=FROZEN["CFG"], TAG="_fwd")
        subprocess.run([sys.executable, os.path.join(HERE, "bt_best.py"), str(tf), bars], env=env, check=True, capture_output=True)
        src = os.path.join(HERE, "..", "results", f"bt_best_fwd_{tf}_trades.csv")
        g = pd.read_csv(src); os.remove(src)
        g = g[g.t.notna()]
        g = g[g.t >= ms(start)].copy()
        B = pd.read_csv(bars)
        t, o, h, l, c = (B[k].values for k in "tohlc")
        S, Z1, Z2 = abc_state(o, h, l, c)
        if len(g):
            k = np.maximum(np.searchsorted(t, g.t.values.astype(np.int64)) - 1, 0)
            d = np.where(g.dir.values == "롱", 1, -1)
            lo, hi = np.minimum(Z1[k], Z2[k]), np.maximum(Z1[k], Z2[k])
            g["abc"] = (S[k] == d) & (g.bot.values <= hi) & (g.top.values >= lo)
            g["Rc"] = [bf.cost_R(r, tf * 60000) for r in g.itertuples()]
        else:
            g["abc"] = []; g["Rc"] = []
        g.drop(columns=["ev"], errors="ignore").to_csv(os.path.join(OUT, f"overlap_{tf}_trades.csv"), index=False)
        a, b = g[g.abc], g[~g.abc]
        d1 = ci(a.R, b.R) if len(a) and len(b) else (float("nan"),) * 3
        d2 = ci(a.Rc, b.Rc) if len(a) and len(b) else (float("nan"),) * 3
        need = FROZEN["NEED"][tf]
        ok = len(g) >= need and d1[1] > 0
        f = lambda x: "—" if x != x else f"{x:+.3f}"
        md.append(f"| {tf // 60}시간 | {len(a)} | {len(b)} | {f(a.R.mean() if len(a) else float('nan'))} | {f(b.R.mean() if len(b) else float('nan'))} | "
                  f"{f(d1[0])} [{f(d1[1])}, {f(d1[2])}] | {f(d2[0])} [{f(d2[1])}, {f(d2[2])}] | {len(g)} / {need} | {'충족' if ok else '미충족'} |")
    md.append("\n재결정 조건 = 총건수 ≥ 필요 총건수 그리고 차이 R의 95% 신뢰구간 하한 > 0 (새 거래만).")
    open(os.path.join(OUT, "summary.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
