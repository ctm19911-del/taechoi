import sys; sys.path.insert(0,'/home/user/cuong/sim')
from startexp import BEST; from score import snapshots; from cuong import ms
for x in [2.8,2.85,2.9,2.95,3.0,3.05,3.1,3.15,3.2]:
    cfg={**BEST,"ovlFast":True,"zzDevX":x}; o=[]
    for tf,t in [("60","2026-12-11T14:09:07Z"),("3","2026-12-11T14:15:22Z")]:
        T=ms(t); s=snapshots(cfg,tf,[T],None,"BTCX")[T]
        big=[b for b in s.live() if abs(b.H-51104.4)<0.5 and abs(b.L-46182.9)<0.5 and b.dir==1 and not b.fast]
        sh=s.snapshot()["short"]
        o.append(f"{tf}m N:"+(",".join(f"{b.top:.0f} f{b.fills}" for b in big) or "-")+f" S:{sh['top']:.0f} f{sh['fills']}")
    print(x," | ".join(o),flush=True)
