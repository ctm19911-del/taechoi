"""가설 확인: 피벗 n봉 고점을 '낮아지는 고점' 스택(새 고점이 더 높으면 그보다 낮은 것 제거)으로 유지하고,
스택 맨 아래 고점 이후 최저점인 피벗 n봉 저점이 확정되면 그 전의 스택 고점마다 (고점 → 그 저점) 파동. 상승은 대칭(높아지는 저점)."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, iso, ms
def waves(tf, t0, t1, n=10):
    bars = [b for b in load(tf) if t0 <= b[0] <= t1]
    hs = [b[2] for b in bars]; ls = [b[3] for b in bars]
    stH, stL, out = [], [], []
    for i in range(2 * n, len(bars)):
        c = i - n
        ph = hs[c] if all(hs[c] > hs[j] for j in range(c - n, c)) and all(hs[c] >= hs[j] for j in range(c + 1, i + 1)) else None
        pl = ls[c] if all(ls[c] < ls[j] for j in range(c - n, c)) and all(ls[c] <= ls[j] for j in range(c + 1, i + 1)) else None
        if ph is not None:
            while stH and stH[-1][0] <= ph: stH.pop()
            stH.append((ph, c))
        if pl is not None:
            while stL and stL[-1][0] >= pl: stL.pop()
            stL.append((pl, c))
            if stH and pl == min(ls[stH[0][1]:i + 1]):
                out.append((iso(bars[i][0]), -1, pl, iso(bars[c][0]), [(h, iso(bars[b][0])) for h, b in stH if b < c]))
        if ph is not None and stL and ph == max(hs[stL[0][1]:i + 1]):
            out.append((iso(bars[i][0]), 1, ph, iso(bars[c][0]), [(l, iso(bars[b][0])) for l, b in stL if b < c]))
    return out
if __name__ == "__main__":
    want = [55992.1, 55483.7, 54000.0, 53188.6, 53038.8]
    for tf in ("1", "2", "30s"):
        print(f"== {tf}: 하락 파동(저점 확정 시각, 저점, 그 전 낮아지는 고점들) 12-03 06:00~14:30")
        for t, d, v, vt, hs in waves(tf, ms("2026-12-02T12:00:00Z"), ms("2026-12-03T14:30:00Z")):
            if d == -1 and t >= "12-03 06":
                hit = [w for w in want if any(abs(h - w) < 1 for h, _ in hs)]
                print(f"   확정 {t} 저점 {v}@{vt} 고점 {len(hs)}개 {[round(h, 1) for h, _ in hs]} | 다섯 중 {len(hit)}")
