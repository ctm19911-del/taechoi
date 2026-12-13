"""Per-sample chart-history start: start = load time - N bars (TV computes the indicator from the first loaded bar).

Overfit guards (user, 12-13):
  1. N is ONE number per TF (hyp A) -- never tuned per sample. The fit set FIT names the samples that fix N.
  2. Load time comes from sim/loads.csv (observed TF switches; 'inferred' rows are bounds from sample times
     until the replay-observed times arrive). An inferred interval is scanned on a grid and the result is
     reported as  O = every load time in the interval matches,  ~ = some do,  x = none.
  3. Fit samples and held-out samples are reported separately.
  4. Hyp B: N is the same number for every TF (indicator computes only the last N bars).

Usage: python3 sim/loadscore.py [Nlo Nhi step]   (fit grid for N, default 200 3000 10)
Output also goes to results/loadscore.txt
"""
import sys, csv, json, os
sys.path.insert(0, "/home/user/cuong/sim")
from startexp import BEST, judge
from score import read, parse_tf, symbol_of, snapshots
from cuong import ms, iso, load, TF_MIN

FIT = {"15s": ["D16", "D17"]}          # samples that fix N, per TF
GRID_PTS = 7                           # load-time grid points inside an inferred interval
NLO, NHI, NST = (int(x) for x in sys.argv[1:4]) if len(sys.argv) >= 4 else (200, 3000, 10)
CFG = {**BEST, **json.loads(os.environ.get("XCFG", "{}"))}

rows = {r["id"]: r for r in read("samples.csv")}
loads = list(csv.DictReader(open("/home/user/cuong/sim/loads.csv")))
OUT = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); OUT.append(s)

def load_grid(L):
    lo, hi = ms(L["load_lo"]), ms(L["load_hi"])
    if lo == hi: return [lo]
    n = GRID_PTS
    g = {lo + (hi - lo) * k // (n - 1) for k in range(n)}
    if L["source"] != "observed": g -= {lo}  # inferred: lo is the last screen of another TF (exclusive)
    return sorted(g) or [hi]

def scored(r):
    tf, _ = parse_tf(r["tf"])
    return tf in TF_MIN and symbol_of(r) is not None and r["fills"] != ""

# sample -> load row
of = {}
for L in loads:
    for sid in L["samples"].split(";"):
        if sid in rows and scored(rows[sid]): of[sid] = L
groups = {}  # load row index -> sample ids
for sid, L in of.items(): groups.setdefault(loads.index(L), []).append(sid)

_cache = {}
def runC(sid, st):
    r = rows[sid]; L = of[sid]; tf = L["tf"]; T = ms(r["screen_utc"])
    key = ("C", sid, st)
    if key not in _cache:
        _cache[key] = judge(r, snapshots({**CFG, "loadT": ms(L["load_hi"])}, tf, [T], st, L["sym"])[T])
    return _cache[key]

def run(Li, N, lt):
    """judge chars for all samples of load row Li with N bars before load time lt."""
    key = (Li, N, lt)
    if key in _cache: return _cache[key]
    L = loads[Li]; tf = L["tf"]; sym = L["sym"]
    st = lt - N * int(round(TF_MIN[tf] * 60000))
    sids = groups[Li]
    if st < load(tf, sym)[0][0]:
        res = {s: "?" for s in sids}
    else:
        T = {s: ms(rows[s]["screen_utc"]) for s in sids}
        snaps = snapshots({**CFG, "loadT": lt}, tf, list(T.values()), st, sym)
        res = {s: judge(rows[s], snaps[T[s]]) for s in sids}
    _cache[key] = res
    return res

def full(sid):
    r = rows[sid]; tf, _ = parse_tf(r["tf"]); T = ms(r["screen_utc"])
    return judge(r, snapshots(CFG, tf, [T], None, symbol_of(r))[T])

# ---- fit: feasible N per TF ----
feas = {}
for tf, ids in FIT.items():
    Lis = sorted({loads.index(of[s]) for s in ids})
    ok = []
    for N in range(NLO, NHI + 1, NST):
        good = True
        for Li in Lis:  # samples sharing a load must agree on one load time
            want = [s for s in ids if loads.index(of[s]) == Li]
            if not any(all(run(Li, N, lt)[s] == "O" for s in want) for lt in load_grid(loads[Li])):
                good = False; break
        if good: ok.append(N)
    feas[tf] = ok
    say(f"[fit] {tf} by {','.join(ids)}: feasible N = {ok if len(ok) < 12 else f'{ok[0]}..{ok[-1]} ({len(ok)} values, step {NST})'}")

def verdict(sid, Ns):
    """O/~/x over every (N in Ns, load time in grid); '-' if no N."""
    if not Ns: return "-", ""
    Li = loads.index(of[sid]); ch = [run(Li, N, lt)[sid] for N in Ns for lt in load_grid(loads[Li])]
    ch2 = [c for c in ch if c != "?"]
    if not ch2: return "?", "데이터 부족"
    k = sum(c == "O" for c in ch2)
    v = "O" if k == len(ch2) else "~" if k else "x"
    other = sorted(set(ch2) - {"O"})
    return v, f"{k}/{len(ch2)}" + (f" (그 외 {''.join(other)})" if other else "")

# hyp C: history start = one fixed clock time per (broadcast, TF) (reloads reuse the cached series), fit by FIT samples
CST = int(os.environ.get("CSTEP", "15"))
feasC = {}
for tf, ids in FIT.items():
    bc = rows[ids[0]]["broadcast"]; t0 = min(ms(rows[s]["screen_utc"]) for s in ids)
    cand = range(t0 - 8 * 3600000, t0, CST * 1000)
    ok = [st for st in cand if all(runC(s, st) == "O" for s in ids)]
    feasC[(bc, tf)] = ok
    say(f"[hyp C] {bc} {tf} fixed start by {','.join(ids)}: " + (f"{iso(ok[0])}..{iso(ok[-1])} ({len(ok)} pts, step {CST}s)" if ok else "none"))

def verdictC(sid):
    L = of[sid]; key = (rows[sid]["broadcast"], L["tf"])
    if key not in feasC or not feasC[key]: return "-", ""
    ch = [runC(sid, st) for st in feasC[key] if st < ms(rows[sid]["screen_utc"])]
    if not ch: return "-", ""
    k = sum(c == "O" for c in ch); other = sorted(set(ch) - {"O"})
    return ("O" if k == len(ch) else "~" if k else "x"), f"{k}/{len(ch)}" + (f" (그 외 {''.join(other)})" if other else "")

fitset = {s for ids in FIT.values() for s in ids}
NB = sorted(set.intersection(*[set(v) for v in feas.values()])) if feas else []
say(f"[hyp B] TF-independent N = {NB if len(NB) < 12 else f'{NB[0]}..{NB[-1]}'}")
say("")
say(f"{'id':4} {'tf':>3} {'load interval':27} {'full':>4} | {'A(TF별 N)':>9} {'':14} | {'B(공통 N)':>9}")
tot = {}
order = sorted(of, key=lambda s: (rows[s]["broadcast"], rows[s]["screen_utc"]))
for part, sel in (("FIT(=N 결정에 사용)", [s for s in order if s in fitset]), ("HELD-OUT(검증)", [s for s in order if s not in fitset])):
    say(f"-- {part}")
    for sid in sel:
        r = rows[sid]; L = of[sid]; tf = L["tf"]
        f0 = judge(r, snapshots({**CFG, "loadT": ms(L["load_hi"])}, tf, [ms(r["screen_utc"])], None, symbol_of(r))[ms(r["screen_utc"])])
        va, da = verdict(sid, feas.get(tf, []))
        vb, db = verdict(sid, NB)
        vc, dc = verdictC(sid)
        say(f"{sid:4} {tf:>3} {L['load_lo'][5:16]}~{L['load_hi'][11:19]} {f0:>4} | {va:>3} {da:20} | {vb:>3} {db:20} | C {vc:>2} {dc}")
        for h, v in (("full", f0 == "O"), ("A", va), ("B", vb), ("C", vc)):
            d = tot.setdefault((part, h), {"O": 0, "~": 0, "n": 0})
            d["n"] += 1
            if v is True or v == "O": d["O"] += 1
            elif v == "~": d["~"] += 1
say("")
for (part, h), d in tot.items():
    say(f"{part:20} {h:4}: O {d['O']}/{d['n']}" + (f", 일부(~) {d['~']}" if d["~"] else ""))
unm = [s for s in rows if scored(rows[s]) and s not in of]
say(f"\n로드 시각 미상(전체 히스토리로만 채점, 위 표에서 제외): {' '.join(unm)}")
os.makedirs("/home/user/cuong/results", exist_ok=True)
open(os.environ.get("OUTF", "/home/user/cuong/results/loadscore.txt"), "w").write("\n".join(OUT) + "\n")
