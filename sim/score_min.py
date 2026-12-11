"""Score on minute-TF samples only (B + A 5m/15m); second-TF rows printed separately as reference."""
import json, sys
from score import evaluate
from cuong import Z, DEFAULTS

def run(cfg, verbose=False):
    s, res, aux = evaluate(cfg)
    mn = [r for r in res if not r["tf"].endswith("s")]
    sc = [r for r in res if r["tf"].endswith("s")]
    out = dict(min=sum(r["all"] for r in mn) / len(mn), n_min=len(mn),
               B=sum(r["all"] for r in mn if r["id"][0] == "B") / sum(1 for r in mn if r["id"][0] == "B"),
               Amin=sum(r["all"] for r in mn if r["id"][0] == "A") / max(1, sum(1 for r in mn if r["id"][0] == "A")),
               sec_ref=sum(r["all"] for r in sc) / max(1, len(sc)), aux=s["aux"],
               rows="".join("1" if r["all"] else "0" for r in mn))
    if verbose:
        for r in mn:
            print(f"{r['id']:4} {r['tf']:>3}{'?' if r['unc'] else ' '} {'OK ' if r['all'] else '-- '} want {r['want']:28} got {r['got']}")
    return out

if __name__ == "__main__":
    BEST = {**DEFAULTS, **Z, "onePos": True, "useArm": True, "armK": 0.0, "zzDevL": 1.5, "zzDevX": 2.0,
            "fastTop": 1.1227, "killThru": 1, "revivePiv": 2}
    extra = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    print(run({**BEST, **extra}, verbose=True))
