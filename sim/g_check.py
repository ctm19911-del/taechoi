"""12-23 방송(FbwTib7evNg) G 표본 대조 + 단서 2·3 추적. data/ 에 12-23 1분봉이 있어야 함(sim/update_data.py).

python3 sim/g_check.py snap    # G1~G11 화면 시각: 설정 Z / Z+상위TF(v101식 next2, v102식) 표시 박스
python3 sim/g_check.py trace   # 파동별 박스 생애(생성·표시 모드·체결·종료 시각): G8 fast 숏, G6/G7 3분 롱, G4/G11 1분 롱
"""
import sys
import cuong as C
from cuong import Sim, TF_MIN, load, ms, iso, Z, DEFAULTS
import score as S
import mtf

CFG = {**DEFAULTS, **Z}
import os
T0, T1 = ms(os.environ.get("G_T0", "2026-12-23T13:30")), ms(os.environ.get("G_T1", "2026-12-23T17:30"))


def fmt(c):
    return (f"{'L' if c['dir'] == 1 else 'S'} {c['top']:.1f}-{c['bot']:.1f} SL{c['sl']:.1f} f{c['fills']} m{c['mode']} k{c['kind']} "
            f"H{c['H']}/L{c['L']} born {iso(c['born'])}")


def snap():
    rows = [r for r in mtf.rows(["G"])]
    need = {}
    for r in rows:
        need.setdefault((r["tf"], r["sym"]), set()).add(ms(r["screen_utc"]))
    variants = {"Z": lambda tf, ts, sym: S.snapshots(CFG, tf, ts, None, sym)}
    for rule in ("next2", "v102"):
        variants[f"Z+{rule}(차트봉)"] = (lambda rule: lambda tf, ts, sym: mtf.snapshots_inject(
            CFG, tf, ts, [h for h in mtf.RULES[rule](tf)], None, sym))(rule)
    res = {}
    for name, f in variants.items():
        for (tf, sym), ts in need.items():
            for t, s in f(tf, ts, sym).items():
                res[(name, tf, t)] = s.snapshot()
    for r in rows:
        t = ms(r["screen_utc"])
        print(f"\n{r['id']} {r['tf']}분 {r['screen_utc']} 쿠엉: {r['dir']} {r['top']}-{r['bottom']} SL{r['sl']} f{r['fills']} {r['shown']}")
        for name in variants:
            sn = res[(name, r["tf"], t)]
            print(f"  {name:16} " + (" | ".join(fmt(c) for c in sn["shown"]) or "표시 없음"))


def trace_wave(tf, d, H, L, fast=None, htfs=()):
    """차트 TF 봉마다: 이 파동 박스가 살아 있는지, 표시 모드, 체결."""
    msb = int(TF_MIN[tf] * 60000)
    bars = [b for b in load(tf) if b[0] <= T1]
    times = [b[0] + msb for b in bars if b[0] >= T0]  # 봉 마감 직후 상태
    snaps = mtf.snapshots_inject(CFG, tf, times, list(htfs)) if htfs else S.snapshots(CFG, tf, times)
    prev = None
    for t in times:
        sn = snaps[t].snapshot()
        hit = [o for o in sn["live"] if o["dir"] == d and abs(o["H"] - H) < 3 and abs(o["L"] - L) < 3
               and (fast is None or (o["kind"] % 10 == 1) == fast)]
        shown = {(c["top"], c["bot"]): c["mode"] for c in sn["shown"]}
        st = ", ".join(f"{o['top']:.1f}-{o['bot']:.1f} k{o['kind']} f{o['fills']} m{shown.get((o['top'], o['bot']), 0)}" for o in hit) or "없음"
        main = [fmt(c) for c in sn["shown"] if c["dir"] == d and c["mode"] == 1]
        line = f"{iso(t - msb)}봉 마감: {st} | 메인 {main[0] if main else '-'}"
        if line.split(": ", 1)[1] != prev:
            print("  " + line)
            prev = line.split(": ", 1)[1]


def trace():
    print("G8: 1분 fast 숏 파동 46918.1/46103.8 (쿠엉 16:27~17:08Z 메인 47138-47024)")
    trace_wave("1", -1, 46918.1, 46103.8, True)
    print("\nG6/G7: 3분 롱 파동 49580/44922 (쿠엉 15:33Z 있음, 16:12Z 사라짐)")
    trace_wave("3", 1, 49580.0, 44922.0)
    print("\nG4/G9/G11: 1분 롱 46109-45667 = 역산 파동 약 49580/45164 일반 (쿠엉 17:17Z 사라짐)")
    trace_wave("1", 1, 49580.0, 45164.0)
    print("\n같은 롱 파동 3분")
    trace_wave("3", 1, 49580.0, 45164.0)


if __name__ == "__main__":
    {"snap": snap, "trace": trace}[sys.argv[1]]()
