"""Fast samples: find up-waves (L then H) whose 1.27 bottom and 0.5%R SL fit the reading, then see what top 1.13/1.1227 needs."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, iso, ms
S = [("B1", "2026-12-08T16:32:02Z", 45775, 45450, 45439, "BTCUSDT"),
     ("A25", "2026-12-09T19:20:32Z", 49150, 48889, 48880, "BTCUSDT"),
     ("D2", "2026-12-11T14:09:07Z", 45543, 44854, 44829, "BTCX"),
     ("C1", "2026-12-06T14:17:39Z", 44500, 44154, 44142, "BTCUSDT")]
for name, t, top, bot, sl, sym in S:
    T = ms(t); bs = [b for b in load("1", sym) if T - 6 * 86400000 <= b[0] < T]
    print(f"== {name} top {top} bot {bot} sl {sl}")
    seen = set()
    for i, lb in enumerate(bs):
        L = lb[3]; H = L + (L - bot) / 0.27; R = H - L
        if R <= 0 or abs((bot - 0.005 * R) - sl) > 2.5: continue
        # H must be a bar high after L, with no lower low in between
        mn = L
        for j in range(i + 1, len(bs)):
            if bs[j][3] < mn: break
            if abs(bs[j][2] - H) <= 3 and bs[j][2] == max(b[2] for b in bs[i:j + 1]):
                Hr = bs[j][2]; Rr = Hr - L; key = (L, Hr)
                if key in seen: break
                seen.add(key)
                need13 = L + (L - top) / 0.13; needL13 = (top + 0.13 * Hr) / 1.13
                print(f"  L {L} {iso(lb[0])}  H {Hr} {iso(bs[j][0])}  bot {L-0.27*Rr:.1f} sl {L-0.275*Rr:.1f}"
                      f" | top1.13 {L-0.13*Rr:.1f} top1.1227 {L-0.1227*Rr:.1f} | 1.13 needs H' {need13:.1f} or L' {needL13:.1f}")
                break
