"""E1~E4: 같은 파동의 일반·fast·ext 박스가 화면 시각 전에 어떤 상태였는지(가격 경로만, 우리 모델 수명 규칙 없이).
박스: 일반 0.786/0.886R(SL 파동끝 밖 0.005R), fast 1.13/1.27R, ext 1.27/1.414R(SL z2 밖 0.005R). TP1 = 기준 + 0.53(파동끝 − 기준),
기준 = 박스 중간(15분 미만) / 일반은 파동 시작점·fast·ext는 z2(15분 이상). 파동 끝 다음 봉부터 화면 시각까지 각 선에 처음 닿은 시각."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, iso, ms, TF_MIN
def find(bars, v, key, before=None, after=None):
    idx = 2 if key == "h" else 3
    c = [b for b in bars if abs(b[idx] - v) < 0.05 and (before is None or b[0] < before) and (after is None or b[0] > after)]
    return c[-1][0] if c else None
def boxes(d, H, L, tfm):
    R = H - L; out = {}
    for name, a, b in (("일반", 0.786, 0.886), ("fast", 1.13, 1.27), ("ext", 1.27, 1.414)):
        if d == 1: z1, z2 = H - a * R, H - b * R
        else: z1, z2 = L + a * R, L + b * R
        if name == "일반": sl = (L - 0.005 * R) if d == 1 else (H + 0.005 * R)
        else: sl = z2 - d * 0.005 * R
        mid = (z1 + z2) / 2
        base = mid if tfm < 15 else ((L if d == 1 else H) if name == "일반" else z2)
        end = H if d == 1 else L
        tp1 = base + 0.53 * (end - base)
        out[name] = dict(z1=z1, mid=mid, z2=z2, sl=sl, tp1=tp1)
    return out
def trace(tag, tf, d, H, Ht, L, Lt, T):
    bars = load(tf); tfm = TF_MIN[tf]
    t0 = max(Ht, Lt)
    seg = [b for b in bars if t0 < b[0] <= T]
    print(f"== {tag} {tf} {'롱' if d == 1 else '숏'} 파동 H{H}@{iso(Ht)} L{L}@{iso(Lt)} → 화면 {iso(T)}  (봉 {len(seg)}개)")
    for name, bx in boxes(d, H, L, tfm).items():
        ev = {}
        fills = 0; tpHit = None
        for b in seg:
            t, o, h, l, c = b
            adv = (lambda x: l <= x) if d == 1 else (lambda x: h >= x)
            fav = (lambda x: h >= x) if d == 1 else (lambda x: l <= x)
            for k in ("z1", "mid", "z2", "sl"):
                if k not in ev and adv(bx[k]): ev[k] = t
            if "z1" in ev and "tp1" not in ev and fav(bx["tp1"]) and t > ev["z1"]: ev["tp1"] = t
        order = sorted(ev.items(), key=lambda kv: kv[1])
        f = sum(1 for k in ("z1", "mid", "z2") if k in ev)
        if "sl" in ev and ("tp1" not in ev or ev["tp1"] > ev["sl"]): st = "손절(SL 도달, TP1 전)"
        elif "tp1" in ev and ("sl" not in ev or ev["tp1"] < ev["sl"]): st = "TP1 도달" + (" → 이후 SL까지 감" if "sl" in ev else "")
        elif f: st = f"체결 {f}/3, 살아 있음"
        else: st = "미체결, 살아 있음"
        print(f"   {name:4} {max(bx['z1'],bx['z2']):.1f}-{min(bx['z1'],bx['z2']):.1f} SL {bx['sl']:.1f} TP1 {bx['tp1']:.1f} | {st} | " +
              ", ".join(f"{k} {iso(v)}" for k, v in order))
# E1 일봉 롱
T1 = ms("2026-12-04T23:34:20Z"); d1 = load("1D")
trace("E1", "1D", 1, 126208.5, find(d1, 126208.5, "h"), 52510.8, find(d1, 52510.8, "l"), T1)
# E2 1분 숏: L 41689.5(12-04), H 48759.3 그 전
T2 = ms("2026-12-05T00:22:20Z"); m1 = load("1")
Lt = find(m1, 41689.5, "l", before=T2); Ht = find(m1, 48759.3, "h", before=Lt)
trace("E2", "1", -1, 48759.3, Ht, 41689.5, Lt, T2)
# E3·E4 30초 숏: H 45903.6, L 44459.5
s30 = load("30s")
for tag, T in (("E3", ms("2026-12-05T00:26:20Z")), ("E4", ms("2026-12-05T00:30:20Z"))):
    Lt = find(s30, 44459.5, "l", before=T); Ht = find(s30, 45903.6, "h", before=Lt)
    trace(tag, "30s", -1, 45903.6, Ht, 44459.5, Lt, T)
