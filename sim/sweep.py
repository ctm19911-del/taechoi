"""Step 4: grid search over hypotheses; writes results/sweep_YYYYMMDD.csv and prints top 10."""
import csv, itertools, json, os, sys, time
from datetime import date
from multiprocessing import Pool
from cuong import Z, DEFAULTS
from score import evaluate, ROOT

GRID = dict(
    h1=[dict(earlyPiv=0, regen=0), dict(earlyPiv=2, regen=0), dict(earlyPiv=0, regen=1),
        dict(earlyPiv=2, regen=1), dict(earlyPiv=2, regen=2)],
    pos=[dict(onePos=o, useArm=a, armK=k) for o, a, k in
         [(False, False, 0), (True, False, 0), (True, True, 0), (True, True, .02), (True, True, .05),
          (True, True, .1), (True, True, .2), (False, True, 0), (False, True, .05), (False, True, .1)]],
    zz=[dict(useXL=False, zzDevL=l) for l in (0.5, 1.0, 1.5)] +
       [dict(useXL=True, zzDevL=l, zzDevX=x) for l in (0.5, 1.0, 1.5) for x in (1.5, 2.0, 3.0)],
    fast=[dict(fastTop=1.13), dict(fastTop=1.1227)],
    disp=[dict(showProv=p, useRange=r) for p in (False, True) for r in (False, True)],
)


def job(parts):
    cfg = {**DEFAULTS, **Z}
    for p in parts:
        cfg.update(p)
    try:
        summ, res, aux = evaluate(cfg)
    except Exception as e:  # keep sweeping
        return cfg, None, repr(e)
    return cfg, summ, "".join("1" if r["all"] else "0" for r in res)


if __name__ == "__main__":
    combos = list(itertools.product(*GRID.values()))
    print(len(combos), "configs", flush=True)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    out = os.path.join(ROOT, "results", f"sweep_{date.today():%Y%m%d}.csv")
    keys = sorted({k for g in GRID.values() for d in g for k in d})
    t0, rows = time.time(), []
    with Pool(os.cpu_count()) as pool, open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(keys + ["all", "price", "fills", "mode", "text", "aux", "rows"])
        for i, (cfg, s, rowbits) in enumerate(pool.imap_unordered(job, combos, chunksize=4)):
            if s is None:
                print("ERR", rowbits, flush=True); continue
            r = [cfg[k] for k in keys] + [round(s[k], 3) if s[k] is not None else "" for k in
                                         ("all", "price", "fills", "mode", "text", "aux")] + [rowbits]
            w.writerow(r); rows.append(r)
            if i % 200 == 0:
                print(i, f"{time.time() - t0:.0f}s", flush=True)
    rows.sort(key=lambda r: (r[len(keys)], r[len(keys) + 5] or 0, r[len(keys) + 4] or 0), reverse=True)
    print("TOP 10 (all, aux, text):")
    print(keys + ["all", "price", "fills", "mode", "text", "aux", "rows(B1..B10)"])
    for r in rows[:10]:
        print(r)
    print("saved", out)
