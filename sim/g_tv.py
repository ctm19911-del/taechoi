"""파이썬 설정 Z vs TV 서버(내장 브라우저, 설정 Z) G 표본 값 대조. 출처: Drive 쿠박스_테스트기록_2026-12-24b.md.
시점 두 가지: full = 화면 시각이 든 봉을 완성봉으로(서버 검증 시점 = 봉 시작과 같은 방식),
             part = 화면 시각까지 끝난 1분봉으로 만든 미완성 봉(방송 화면 방식, score.py).
사용: python3 sim/g_tv.py
"""
import cuong as C
from cuong import ms, iso, Z, DEFAULTS, TF_MIN
import score as S

CFG = {**DEFAULTS, **Z}
# (id, tf, 화면 UTC, TV 값 목록: (dir, top, bot, sl or None, fills or None, mode 1/2))
TV = [
    ("G1", "5", "2026-12-23T15:04:36Z", [(-1, 46954.6, 46872.5, None, 2, 1), (1, 45918.8, 45453.0, None, None, 2)]),
    ("G2", "1", "2026-12-23T15:05:36Z", [(-1, 46954.6, 46872.5, 47052.3, 2, 1)]),
    ("G3", "1", "2026-12-23T15:12:36Z", [(1, 46525.1, 46475.1, None, None, 2)]),
    ("G4", "1", "2026-12-23T15:20:36Z", [(1, 46137.3, 46040.5, 46037.1, 1, 1)]),
    ("G5", "240", "2026-12-23T15:33:36Z", [(1, 45519.4, 45002.8, None, 0, None)]),
    ("G5x", "1D", "2026-12-23T15:33:36Z", [(-1, 50122.2, 49260.7, 51147.5, 1, None)]),
    ("G6", "3", "2026-12-23T15:35:36Z", [(1, 46137.3, 46040.5, None, 1, 1)]),
    ("G7", "3", "2026-12-23T16:12:31Z", [(1, 45918.8, 45453.0, 44898.7, None, 2)]),
    ("G8", "1", "2026-12-23T16:27:36Z", [(-1, 46825.3, 46743.8, 46922.2, 3, 1)]),
    ("G9", "1", "2026-12-23T16:32:36Z", [(1, 45918.8, 45453.0, None, None, 2)]),
    ("G11", "1", "2026-12-23T17:19:36Z", [(1, 46137.3, 46040.5, None, 1, 1), (-1, 47138.0, 47024.0, None, None, 2)]),
]


def full_state(tf, st):
    msb = int(TF_MIN[tf] * 60000)
    return C.run_full(CFG, tf, st - st % msb)


def fmt(c):
    return (f"{'L' if c['dir'] == 1 else 'S'} {c['top']:.1f}-{c['bot']:.1f} SL{c['sl']:.1f} f{c['fills']} m{c['mode']} k{c['kind']} "
            f"H{c['H']}/L{c['L']}")


def same(c, v):
    d, top, bot, sl, f, m = v
    ok = c["dir"] == d and abs(c["top"] - top) < 0.15 and abs(c["bot"] - bot) < 0.15
    if ok and sl is not None:
        ok = abs(c["sl"] - sl) < 0.15
    det = []
    if ok and f is not None and c["fills"] != f:
        det.append(f"체결 {c['fills']}≠{f}")
    if ok and m is not None and c["mode"] != m:
        det.append(f"모드 {c['mode']}≠{m}")
    return ok, det


def main():
    last = C.load("1")[-1][0]
    print("1분봉 끝:", iso(last))
    part = {}
    need = {}
    for gid, tf, t, _ in TV:
        need.setdefault(tf, set()).add(ms(t))
    for tf, ts in need.items():
        for t, s in S.snapshots(CFG, tf, ts).items():
            part[(tf, t)] = s.snapshot()
    for gid, tf, t, vals in TV:
        st = ms(t)
        res = {"full": full_state(tf, st).snapshot(), "part": part[(tf, st)]}
        print(f"\n{gid} {tf} {t}  TV: " + " | ".join(f"{'L' if v[0] == 1 else 'S'} {v[1]}-{v[2]} SL{v[3]} f{v[4]} m{v[5]}" for v in vals))
        for k, sn in res.items():
            cands = sn["shown"] + [dict(x, sl=float('nan'), mode=0) for x in sn["live"]
                                   if not any(c["top"] == x["top"] and c["bot"] == x["bot"] for c in sn["shown"])]
            verdict = []
            for v in vals:
                hit = [(c, same(c, v)[1]) for c in cands if same(c, v)[0]]
                verdict.append("✓" + ("(" + ",".join(hit[0][1]) + ")" if hit[0][1] else "") if hit else "✗")
            print(f"  {k:4} {' '.join(verdict):12} 표시: " + (" | ".join(fmt(c) for c in sn["shown"]) or "없음"))


if __name__ == "__main__":
    main()
