"""Variant G': the FIRST qualifying swing after the absolute extreme (extreme over [12-10 18:00, wave end]).
Same qualification as d20_bos.pick (valid leg + broke the opposite swing just before it)."""
import sys; sys.path.insert(0, "/home/user/cuong/sim")
from cuong import load, ms
import importlib.util
spec = importlib.util.spec_from_file_location('m', '/home/user/cuong/sim/d20_bos.py')
src = open('/home/user/cuong/sim/d20_bos.py').read().split('for tf in (')[0]
exec(src)
ST = {"D7": "2026-12-11T01:15:00Z", "D14": "2026-12-11T11:15:00Z", "D5": "2026-12-11T07:45:00Z"}
for tf in ("15s", "1", "3"):
    allb = [b for b in load(tf) if b[0] >= ms("2026-12-10T18:00:00Z")]
    for sid, d, tgt, endt in W:
        bs = [b for b in allb if b[0] <= ms(endt)]; endi = len(bs) - 1
        hi = (lambda b: b[2]) if d == -1 else (lambda b: -b[3]); lo = (lambda b: b[3]) if d == -1 else (lambda b: -b[2])
        K, J = ("H", "L") if d == -1 else ("L", "H")
        i0 = next(i for i, b in enumerate(bs) if b[0] >= ms(ST[sid]))
        ext = max(range(i0, endi + 1), key=lambda i: (hi(bs[i]), i))
        res = {}
        for kind, p in [("zz", k / 100) for k in range(5, 101, 5)] + [("piv", n) for n in range(2, 41, 2)]:
            sw = zz_swings(bs, p / 100) if kind == "zz" else piv_swings(bs, p)
            sw = [s for s in sw if s[1] < endi]
            got = None
            for k, (kd, i) in enumerate(sw):
                if kd != K or i <= ext: continue
                if max(hi(b) for b in bs[i:endi + 1]) > hi(bs[i]): continue
                prev = [s for s in sw[:k] if s[0] == J]
                if prev and min(lo(b) for b in bs[i:endi + 1]) < lo(bs[prev[-1][1]]): got = i; break
            v = None if got is None else (bs[got][2] if d == -1 else bs[got][3])
            res.setdefault(v, []).append(f"{kind}{p}")
        print("   ★", tf, sid, res.get(tgt))
        print(f"[{tf:>3}] {sid} 목표 {tgt} (극값 {bs[ext][2] if d==-1 else bs[ext][3]} @{f(bs[ext][0])}): " +
              "; ".join(f"{'★' if v == tgt else ''}{v}: {ps[0]}~{ps[-1]}({len(ps)})" for v, ps in res.items()), flush=True)
