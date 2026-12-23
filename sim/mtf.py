"""상위 TF 파동 박스를 차트 TF에 합치는 파이썬 흉내 (TV v102 in_65 useHtf + in_70 htfWin + in_71 htfBars).

- 상위 TF 박스 = 그 TF 차트를 같은 설정으로 따로 돌린 결과의 살아 있는 박스(체결·종료도 그 TF 봉 기준).
- request.security lookahead_off: 화면 시각까지 '완성된' 상위 TF 봉만 반영.
- 겹침 검사에서 빠짐(따로 돌리니 자연히 막지도 막히지도 않음).
- 같은 dir·H·L·fast 박스가 차트 TF에도 있으면 상위 TF 쪽을 남김(htfWin). 상위 TF끼리는 큰 TF 우선.
- 표시 선택(f_pick)은 차트 TF 종가로, 합친 목록 전체에 같은 규칙을 적용.

coverage(): 표본마다 차트 TF 이상 각 TF에서 쿠엉 박스와 같은 박스(±0.05%)가 살아 있는지 / 그 TF 단독 표시인지.
사용: python3 sim/mtf.py cov [id접두,...]
"""
import copy, sys, types
from collections import defaultdict
import cuong as C
from cuong import Sim, TF_MIN, load, ms, iso, Z, DEFAULTS
import score as S

ORDER = ["1", "3", "5", "15", "30", "60", "240", "1D"]


def htf_states(cfg, tf, times, sym="BTCUSDT"):
    """상위 TF 상태: 화면 시각 st까지 끝난 봉만 넣은 Sim 복사본."""
    msb = int(TF_MIN[tf] * 60000)
    bars = load(tf, sym)
    sim, out, k = Sim(cfg, TF_MIN[tf]), {}, 0
    for st in sorted(set(times)):
        while k < len(bars) and bars[k][0] + msb <= st:
            sim.step(*bars[k]); k += 1
        out[st] = copy.deepcopy(sim)
    return out


def combine(chart, htfs):
    """chart: Sim (차트 TF). htfs: [(tf, Sim)] 작은 TF부터. chart.live/f_pick을 합친 목록으로 바꿈."""
    base_live = chart.live

    def live(self):
        lv = [(o, None) for o in base_live()]
        for tf, hs in htfs:
            for o in hs.live():
                lv.append((o, tf))
        keep = []
        for i, (o, tf) in enumerate(lv):
            key = (o.dir, o.H, o.L, o.fast)
            rk = -1 if tf is None else ORDER.index(tf)
            beaten = any((o2.dir, o2.H, o2.L, o2.fast) == key and (-1 if t2 is None else ORDER.index(t2)) > rk
                         for j, (o2, t2) in enumerate(lv) if j != i)
            if not beaten:
                o.htf = tf
                keep.append(o)
        return keep

    chart.live = types.MethodType(live, chart)
    return chart


def match(o, r):
    t, tt = S.px(r["top"])
    if abs(o["top"] - t) > tt:
        return False
    if r["bottom"]:
        b, bt = S.px(r["bottom"])
        return abs(o["bot"] - b) <= bt
    return True


def rows(prefixes=None):
    out = []
    for r in S.read("samples.csv"):
        tf, unc = S.parse_tf(r["tf"])
        sym = S.symbol_of(r)
        if not tf or tf not in TF_MIN or tf.endswith("s") or sym is None or "replay" in r["notes"].lower():
            continue
        if prefixes and not any(r["id"].startswith(p) for p in prefixes):
            continue
        out.append({**r, "tf": tf, "sym": sym})
    return out


def coverage(cfg, prefixes=None):
    rs = rows(prefixes)
    need = defaultdict(set)
    for r in rs:
        need[(r["tf"], r["sym"])].add(ms(r["screen_utc"]))
        for tf in ORDER[ORDER.index(r["tf"]) + 1:] if r["tf"] in ORDER else []:
            if C.os.path.exists(C.os.path.join(C.DATA, f"{r['sym']}_{C.TF_FILE[tf]}.csv")):
                need[("H" + tf, r["sym"])].add(ms(r["screen_utc"]))
    st = {}
    for (tf, sym), ts in need.items():
        if tf.startswith("H"):
            for t, s in htf_states(cfg, tf[1:], ts, sym).items():
                st[(tf, sym, t)] = s
        else:
            for t, s in S.snapshots(cfg, tf, ts, None, sym).items():
                st[(tf, sym, t)] = s
    lines = []
    for r in rs:
        t = ms(r["screen_utc"])
        if r["dir"] == "none" or not r["top"]:
            continue
        d = 1 if r["dir"] == "long" else -1
        hits = []
        for tf in ORDER[ORDER.index(r["tf"]):] if r["tf"] in ORDER else [r["tf"]]:
            key = (tf if tf == r["tf"] else "H" + tf, r["sym"], t)
            if key not in st or (tf != r["tf"] and not __import__("os").path.exists(C.os.path.join(C.DATA, f"{r['sym']}_{C.TF_FILE[tf]}.csv"))):
                continue
            s = st[key]
            snap = s.snapshot()
            for o in snap["live"]:
                if o["dir"] == d and match(o, r):
                    shown = any(c["dir"] == d and c["top"] == o["top"] and c["bot"] == o["bot"] for c in snap["shown"])
                    hits.append(f"{tf}{'*' if shown else ''}(k{o['kind']} f{o['fills']} H{o['H']}/L{o['L']})")
                    break
        lines.append(f"{r['id']:4} {r['tf']:>3} {r['dir']:5} {r['top']}-{r['bottom']} f{r['fills']}: " + (" ".join(hits) or "—"))
    return lines


if __name__ == "__main__":
    cfg = {**DEFAULTS, **Z}
    if sys.argv[1] == "cov":
        pre = sys.argv[2].split(",") if len(sys.argv) > 2 else None
        print("\n".join(coverage(cfg, pre)))


RULES = {
    "none": lambda tf: [],
    "all": lambda tf: ORDER[ORDER.index(tf) + 1:] if tf in ORDER else [],
    "upto60": lambda tf: [x for x in ORDER[ORDER.index(tf) + 1:] if TF_MIN[x] <= 60] if tf in ORDER else [],
    "upto240": lambda tf: [x for x in ORDER[ORDER.index(tf) + 1:] if TF_MIN[x] <= 240] if tf in ORDER else [],
    "next2": lambda tf: ORDER[ORDER.index(tf) + 1:ORDER.index(tf) + 3] if tf in ORDER else [],
    "x4plus": lambda tf: [x for x in ORDER if tf in ORDER and TF_MIN[x] >= 3 * TF_MIN[tf]],
    "v102": lambda tf: [x for x in ("60", "240", "1D") if tf in ORDER and TF_MIN[x] > TF_MIN[tf]],
}


def evaluate(cfg, rule, verbose=False):
    orig = S.snapshots

    def snaps(cfg_, tf, times, start=None, sym="BTCUSDT"):
        out = orig(cfg_, tf, times, start, sym)
        hs = [h for h in RULES[rule](str(tf)) if C.os.path.exists(C.os.path.join(C.DATA, f"{sym}_{C.TF_FILE[h]}.csv"))]
        hst = {h: htf_states(cfg_, h, times, sym) for h in hs}
        for t, s in out.items():
            combine(s, [(h, hst[h][t]) for h in hs])
        return out

    S.snapshots = snaps
    try:
        return S.evaluate(cfg, verbose=verbose)
    finally:
        S.snapshots = orig


# ---- v101식: 상위 TF 파동 확정 → 차트 TF에 박스 생성, 체결·종료는 차트 TF 봉 ----
def _hook_legs(hs):
    hs._legs = []
    orig = hs.f_onLeg

    def f(lvl, nl, H, L, Hb, Lb, rawH, rawL):
        if nl != 0:
            hs._legs.append((lvl, nl, H, L))
        return orig(lvl, nl, H, L, Hb, Lb, rawH, rawL)
    hs.f_onLeg = f


def _inject(chart, tf, legs):
    c = chart.cfg
    for lvl, nl, H, L in legs:
        for fast in ((False, True) if c["showFast"] else (False,)):
            if lvl == 0 and not c["showSmall"]:
                continue
            same = [o for o in chart.pool if not o.done and o.dir == nl and o.H == H and o.L == L and o.fast == fast]
            if same:  # htfWin: 같은 파동 박스는 상위 TF로 표시만 바꿈
                for o in same:
                    o.htf = tf
                continue
            n = chart.f_make(nl, lvl, H, L, fast, False)
            if n is None:
                continue
            n.qual = chart.f_qual(n)
            n.stars = min(chart.f_stars(n), 3)
            n.htf = tf
            chart.f_draw(n)
            chart.pool.append(n)


def _patch_ovl(chart):
    orig = chart.f_ovl

    def f(o, d, top, bot):  # 상위 TF 박스는 겹침 검사에서 빠짐
        if o is not None and getattr(o, "htf", None):
            return False
        return orig(o, d, top, bot)
    chart.f_ovl = f


def snapshots_inject(cfg, tf, times, htfs, start=None, sym="BTCUSDT"):
    tf = str(tf)
    ms_tf = int(round(TF_MIN[tf] * 60_000))
    bars, ones = load(tf, sym), load("1", sym)
    sim = Sim(cfg, TF_MIN[tf]); _patch_ovl(sim)
    H = []
    for h in htfs:
        hs = Sim(cfg, TF_MIN[h]); _hook_legs(hs)
        H.append([h, hs, load(h, sym), 0, int(TF_MIN[h] * 60000)])
    out, k, j = {}, 0, 0
    pend = {}

    def adv_htf(upto):  # 상위 TF 봉 중 끝난 시각 <= upto 인 것
        for e in H:
            h, hs, hb, kk, hm = e
            while kk < len(hb) and hb[kk][0] + hm <= upto:
                hs.step(*hb[kk]); kk += 1
                if hs._legs:
                    if not hasattr(sim, "t"):  # 차트 계산 시작 전: 레벨별 최근 10개만 보관
                        for lg in hs._legs:
                            pend.setdefault((h, lg[0]), []).append(lg)
                            pend[(h, lg[0])] = pend[(h, lg[0])][-10:]
                    else:
                        _inject(sim, h, hs._legs)
                    hs._legs = []
            e[3] = kk

    for st in sorted(set(times)):
        cur = st - st % ms_tf
        while k < len(bars) and bars[k][0] < cur:
            adv_htf(bars[k][0])
            if start is None or bars[k][0] >= start:
                sim.step(*bars[k])
                if pend:
                    for (h_, _), lgs in sorted(pend.items(), key=lambda x: x[1][0][0]):
                        _inject(sim, h_, lgs)
                    pend.clear()
            k += 1
        adv_htf(min(cur, st))
        while j < len(ones) and ones[j][0] < cur:
            j += 1
        part, jj = [], j
        while jj < len(ones) and ones[jj][0] + 60000 <= st:
            part.append(ones[jj]); jj += 1
        s2 = copy.deepcopy(sim)
        if part:
            s2.step(cur, part[0][1], max(b[2] for b in part), min(b[3] for b in part), part[-1][4])
        else:
            o = ones[j][1] if j < len(ones) else bars[k - 1][4]
            s2.step(cur, o, o, o, o)
        out[st] = s2
    return out


def evaluate_inject(cfg, rule, verbose=False):
    orig = S.snapshots

    def snaps(cfg_, tf, times, start=None, sym="BTCUSDT"):
        if str(tf).endswith("s"):
            return orig(cfg_, tf, times, start, sym)
        hs = [h for h in RULES[rule](str(tf)) if C.os.path.exists(C.os.path.join(C.DATA, f"{sym}_{C.TF_FILE[h]}.csv"))]
        return snapshots_inject(cfg_, tf, times, hs, start, sym)

    S.snapshots = snaps
    try:
        return S.evaluate(cfg, verbose=verbose)
    finally:
        S.snapshots = orig
