"""E5~E24(12-03, v0.9.3): 같은 파동의 일반·fast·ext 박스 상태(화면 시각 전, 가격 경로만). v0.9.3 SL 여유 0.01R(범례 0.01, E5·E8 SL과 일치).
TP1은 우리 식(박스 중간 + 0.53(파동끝 − 중간))이라 화면 TP1 값과 다름 — 상태 판정은 손절/통과/체결만 신뢰."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, iso, ms
SLB = 0.01
L0, L0t = 50818.9, ms("2026-12-03T12:55:00Z")
W = {  # name: (dir, H, Ht, L, Lt)
    "W55992": (-1, 55992.1, ms("2026-12-03T09:08:00Z"), L0, L0t),
    "W55484": (-1, 55483.7, ms("2026-12-03T09:29:00Z"), L0, L0t),
    "W54000": (-1, 54000.0, ms("2026-12-03T10:11:00Z"), L0, L0t),
    "W53189": (-1, 53188.6, ms("2026-12-03T11:20:00Z"), L0, L0t),
    "W53039": (-1, 53038.8, ms("2026-12-03T11:18:00Z"), L0, L0t),
    "W55029L": (1, 55029.4, ms("2026-12-03T16:05:00Z"), 52195.4, ms("2026-12-03T14:46:00Z")),
}
ROWS = [("E5", "1", "W53039", "fast"), ("E6", "30s", "W53039", "fast"), ("E8", "1", "W54000", "일반"), ("E9", "2", "W53189", "fast"),
        ("E10", "2", "W53189", "fast"), ("E11", "2", "W54000", "일반"), ("E13", "30s", "W55484", "일반"), ("E14", "30s", "W55484", "일반"),
        ("E15", "1", "W55992", "일반"), ("E16", "30s", "W55484", "일반"), ("E17", "30s", "W55484", "일반"), ("E19", "1", "W55992", "일반"),
        ("E20", "1", "W55029L", "일반"), ("E21", "1", "W55992", "일반"), ("E22", "1", "W55029L", "일반"), ("E23", "1", "W55029L", "일반")]
SCR = {r["id"]: r["screen_utc"] for r in __import__("csv").DictReader(open("/home/user/cuong/samples.csv"))}
def boxes(d, H, L):
    R = H - L; out = {}
    for name, a, b in (("일반", 0.786, 0.886), ("fast", 1.13, 1.27), ("ext", 1.27, 1.414)):
        z1, z2 = (H - a * R, H - b * R) if d == 1 else (L + a * R, L + b * R)
        sl = ((L - SLB * R) if d == 1 else (H + SLB * R)) if name == "일반" else z2 - d * SLB * R
        out[name] = dict(z1=z1, mid=(z1 + z2) / 2, z2=z2, sl=sl)
    return out
def state(tf, d, H, Ht, L, Lt, T, bx):
    seg = [b for b in load(tf) if max(Ht, Lt) < b[0] <= T]
    ev = {}
    for t, o, h, l, c in seg:
        adv = (lambda x: l <= x) if d == 1 else (lambda x: h >= x)
        for k in ("z1", "mid", "z2", "sl"):
            if k not in ev and adv(bx[k]): ev[k] = t
    f = sum(1 for k in ("z1", "mid", "z2") if k in ev)
    if "sl" in ev: s = f"손절 {iso(ev['sl'])[6:]}"
    elif f: s = f"{f}/3 체결(첫 {iso(ev['z1'])[6:]}), 살아 있음"
    else: s = "미체결, 살아 있음"
    return s
if __name__ == "__main__":
  print("SL 여유 0.01R. 상태 = 파동 끝 다음 봉부터 화면 시각까지 그 TF 가격 경로.")
  for rid, tf, w, kind in ROWS:
      d, H, Ht, L, Lt = W[w]; T = ms(SCR[rid]); bs = boxes(d, H, L)
      print(f"{rid:4} {tf:>3} {SCR[rid][11:19]} 쿠엉={kind:4} 파동 {H}/{L} | " +
            " | ".join(f"{n} {max(b['z1'],b['z2']):.0f}-{min(b['z1'],b['z2']):.0f}: {state(tf, d, H, Ht, L, Lt, T, b)}" for n, b in bs.items()))
  # E7 후보 찾기: fast/ext 숏, 박스 53829-53714 SL 53837
  m1 = load("1"); T7 = ms(SCR["E7"])
  for name, a, b in (("fast", 1.13, 1.27), ("ext", 1.27, 1.414)):
      R = (53829 - 53714) / (b - a); L = 53714 - a * R; H = L + R
      lows = [(iso(x[0]), x[3]) for x in m1 if ms("2026-12-03T00:00:00Z") <= x[0] < T7 and abs(x[3] - L) <= 6]
      highs = [(iso(x[0]), x[2]) for x in m1 if ms("2026-12-03T00:00:00Z") <= x[0] < T7 and abs(x[2] - H) <= 6]
      print(f"E7 {name}: R {R:.0f} H {H:.1f} L {L:.1f} | 저점 후보 {lows[:4]} | 고점 후보 {highs[:4]}")
