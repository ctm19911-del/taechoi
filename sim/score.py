"""Step 3: score a setting against broadcast samples (samples.csv + samples_aux.csv).

Main score  = share of rows where price (top/bottom ±3), fills and shown-mode all match.
Text score  = reference only (가벼운 타점 / 급하게 / ★ count / 진입 신중|로스 좁음).
Aux checks  = reference only: box absent, last ended-position label, box left edge (±2 bars).
Rows with tf '?' or flagged replay are skipped.
"""
import re
import copy, csv, os, sys
from collections import defaultdict
from cuong import Sim, TF_MIN, load, ms, iso, Z

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TOL = 3.0      # old absolute tolerance (kept for reference)
TOLPCT = 0.05  # match tolerance = ±0.05% of the read price (same as the daily test)


def read(name):
    with open(os.path.join(ROOT, name), newline="") as f:
        return list(csv.DictReader(f))


def parse_tf(raw):
    """'15?' -> ('15', True); '30s' -> ('30s', False). Returns (tf, uncertain)."""
    unc = "?" in raw
    tf = raw.replace("?", "").strip()
    if re.fullmatch(r"\d+m", tf):  # '1m' -> '1' (minute TFs are bare numbers)
        tf = tf[:-1]
    if re.fullmatch(r"\d+h", tf):  # '1h' -> '60'
        tf = str(int(tf[:-1]) * 60)
    if tf.upper() in ("1D", "D"):
        tf = "1D"
    return tf, unc


def symbol_of(row):
    n = row.get("notes", "")
    if "SOXL" in n or "Bitget" in n:
        return None
    by, bn = n.find("Bybit"), n.find("Binance")
    if by >= 0 and (bn < 0 or by < bn):  # exchange = the first one named in notes
        return None
    return "ETHUSDT" if "ETHUSDT" in n else "BTCUSDT"


def snapshots(cfg, tf, times, start=None, sym="BTCUSDT"):
    """One pass per TF; at each screen time deep-copy state and add the partial current bar.
    The partial bar is built from completed 1m bars (minute TFs) or 1s bars (second TFs)."""
    tf = str(tf)
    ms_tf = int(round(TF_MIN[tf] * 60_000))
    base = "1s" if tf.endswith("s") else "1"
    step = 1000 if base == "1s" else 60_000
    times = sorted(set(times))
    bars, ones = load(tf, sym), load(base, sym)
    sim, out, k, j = Sim(cfg, TF_MIN[tf]), {}, 0, 0
    for st in times:
        cur = st - st % ms_tf
        while k < len(bars) and bars[k][0] < cur:
            if start is None or bars[k][0] >= start:
                sim.step(*bars[k])
            k += 1
        while j < len(ones) and ones[j][0] < cur:
            j += 1
        part = []
        jj = j
        while jj < len(ones) and ones[jj][0] + step <= st:
            part.append(ones[jj]); jj += 1
        s2 = copy.deepcopy(sim)
        if part:
            s2.step(cur, part[0][1], max(b[2] for b in part), min(b[3] for b in part), part[-1][4])
        else:
            o = ones[j][1] if j < len(ones) else bars[k - 1][4]
            s2.step(cur, o, o, o, o)
        out[st] = s2
    return out


def px(v):
    """Price cell -> (value, tolerance ±TOLPCT%). '4710x' (last digit unreadable) -> (47105, tol + 5)."""
    v = v.strip()
    if v.endswith("x"):
        f = float(v[:-1] + "5"); return f, f * TOLPCT / 100 + 5
    f = float(v); return f, f * TOLPCT / 100


def text_flags(txt):
    if not txt or txt.startswith("("):
        return None
    return dict(light="가벼운 타점" in txt, hurried="급하게" in txt, stars=txt.count("★"),
                caution=("진입 신중" in txt) or ("로스 좁음" in txt))


REF_ON = set()  # broadcast ids known to have the ref option on even without a sampled gray row


def evaluate(cfg, verbose=False, start=None):
    rows = []
    for r in read("samples.csv"):
        tf, unc = parse_tf(r["tf"])
        sym = symbol_of(r)
        if not tf or tf not in TF_MIN or sym is None or "replay" in r["notes"].lower() or (r["fills"] == "" and r["dir"] != "none"):
            continue
        rows.append({**r, "tf": tf, "unc": unc, "sym": sym})
    aux = [{**a, "sym": "BTCUSDT"} for a in read("samples_aux.csv")]
    need = defaultdict(set)
    for r in rows + aux:
        need[(r["tf"], r["sym"])].add(ms(r["screen_utc"]))
    sims = {}
    for (tf, sym), ts in need.items():
        for t, s in snapshots(cfg, tf, ts, start, sym).items():
            sims[(tf, sym, t)] = s
    # '포지션 중에도 다음 타점 박스를 참고로 표시' option (12-14, user): a broadcast with any gray (ref) row has it ON (strict).
    # Otherwise it may be OFF: a row whose screen shows no box in that direction (want none) also passes when our model is in a
    # position and only shows a gray ref box there (with the option off that box would be hidden). REF_ON overrides by broadcast id.
    refOn = {r["broadcast"] for r in read("samples.csv") if r["shown"] == "ref"} | REF_ON
    res = []
    for r in rows:
        sim = sims[(r["tf"], r["sym"], ms(r["screen_utc"]))]
        snap = sim.snapshot()
        refOpt = "on" if r["broadcast"] in refOn else "maybe_off"
        if r["dir"] == "none":  # screen shows no box at all (within the stated range 'a.bk~c.dk', if any)
            mr = re.search(r"([\d.]+)k~([\d.]+)k", r["notes"])
            lo, hi = (float(mr.group(1)) * 1000, float(mr.group(2)) * 1000) if mr else (-1e18, 1e18)
            vis = [c for c in snap["shown"] if (c["mode"] == 1 or (c["mode"] == 2 and refOpt == "on")) and c["bot"] <= hi and c["top"] >= lo]
            ok = not vis
            res.append(dict(refOpt=refOpt, id=r["id"], tf=r["tf"], unc=r["unc"], price=ok, fills=ok, mode=ok, all=ok, text=None,
                            got=", ".join(f"{c['top']:.1f}-{c['bot']:.1f} d{c['dir']} f{c['fills']} m{c['mode']}" for c in vis) or None,
                            want=f"박스 없음 {lo:.0f}~{hi:.0f}" if mr else "박스 없음"))
            continue
        d = 1 if r["dir"] == "long" else -1
        o = snap[r["dir"]]
        for c in snap["shown"]:  # prefer a shown box of this direction at the sampled price
            if c["dir"] == d and abs(c["top"] - px(r["top"])[0]) <= px(r["top"])[1]:
                o = c
                break
        want_mode = {"main": 1, "ref": 2, "none": 0}[r["shown"]]
        got_mode = o["mode"] if o else 0
        price = fills = False
        if o:
            price = abs(o["top"] - px(r["top"])[0]) <= px(r["top"])[1] and (not r["bottom"] or abs(o["bot"] - px(r["bottom"])[0]) <= px(r["bottom"])[1])
            fills = r["fills"] == "" or o["fills"] == int(r["fills"])
        inPos = any(c["fills"] > 0 for c in snap["shown"])
        if want_mode == 0:
            price = fills = o is None
            if refOpt == "maybe_off" and o is not None and got_mode == 2 and inPos:
                price = fills = True
                got_mode = 0
        mode = got_mode == want_mode
        tf_ = text_flags(r["text"])
        txt = None
        if tf_ is not None and o:
            txt = sum([tf_["light"] == o["light"], tf_["hurried"] == o["hurried"],
                       tf_["stars"] == o["starTxt"], tf_["caution"] == o["caution"]]) / 4
        res.append(dict(refOpt=refOpt, id=r["id"], tf=r["tf"], unc=r["unc"], price=price, fills=fills, mode=mode, all=price and fills and mode, text=txt,
                        got=None if not o else f"{o['top']:.1f}-{o['bot']:.1f} f{o['fills']} m{o['mode']} k{o['kind']} "
                                                f"H{o['H']}/L{o['L']} born {iso(o['born'])}",
                        want=f"{r['top']}-{r['bottom']} f{r['fills']} {r['shown']}"))
    auxres = []
    for a in aux:
        sim = sims[(a["tf"], a["sym"], ms(a["screen_utc"]))]
        d = 1 if a["dir"] == "long" else -1
        live = [b for b in sim.live()]
        ok = None
        if a["check"] == "absent":
            ok = not any(b.dir == d and b.fast == bool(int(a["fast"])) and abs(b.H - float(a["H"])) < .5
                         and abs(b.L - float(a["L"])) < .5 for b in live)
        elif a["check"] == "lastEnd":
            ok = bool(sim.ended) and sim.ended[-1].endTxt == a["value"]
        elif a["check"] == "born":
            snap = sim.snapshot()
            tgt = ms(a["value"])
            if a["H"]:
                cand = [b for b in live if b.dir == d and abs(b.H - float(a["H"])) < .5 and abs(b.L - float(a["L"])) < .5
                        and b.fast == bool(int(a["fast"]))]
                born = cand[0].born if cand else None
            else:
                born = snap[a["dir"]]["born"] if snap[a["dir"]] else None
            ok = born is not None and abs(born - tgt) <= 2 * TF_MIN[a["tf"]] * 60_000
        auxres.append(dict(id=a["id"], check=a["check"], ok=ok))
    n = len(res)
    summ = dict(n=n, all=sum(r["all"] for r in res) / n, price=sum(r["price"] for r in res) / n,
                fills=sum(r["fills"] for r in res) / n, mode=sum(r["mode"] for r in res) / n)
    for g, sel in (("B", lambda r: r["id"].startswith("B")), ("A", lambda r: r["id"].startswith("A")),
                   ("min", lambda r: not r["tf"].endswith("s")), ("sec", lambda r: r["tf"].endswith("s"))):
        sub = [r for r in res if sel(r)]
        summ["all_" + g] = sum(r["all"] for r in sub) / len(sub) if sub else None
    tx = [r["text"] for r in res if r["text"] is not None]
    summ["text"] = sum(tx) / len(tx) if tx else None
    summ["aux"] = sum(1 for a in auxres if a["ok"]) / len(auxres) if auxres else None
    if verbose:
        for r in res:
            print(f"{r['id']:4} {r['tf']:>3}{'?' if r['unc'] else ' '} {'OK ' if r['all'] else '-- '} p{int(r['price'])} f{int(r['fills'])} m{int(r['mode'])} "
                  f"want {r['want']:28} got {r['got']}")
        for a in auxres:
            print(f"{a['id']:4} aux {a['check']:8} {'OK' if a['ok'] else '--'}")
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in summ.items()})
    return summ, res, auxres


if __name__ == "__main__":
    import json
    cfg = json.loads(sys.argv[1]) if len(sys.argv) > 1 else Z
    evaluate(cfg, verbose=True)
