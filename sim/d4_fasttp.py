import sys; sys.path.insert(0,'/home/user/cuong/sim')
from startexp import BEST; from score import snapshots; from cuong import ms
cases=[("B1","5","2026-12-08T16:32:02Z",45775,"BTCUSDT"),("A25","30s","2026-12-09T19:20:32Z",49150,"BTCUSDT"),("D2","60","2026-12-11T14:09:07Z",45543,"BTCX")]
for ft in (1.1227,1.13):
  for fm in (False,True):
    cfg={**BEST,"ovlFast":True,"zzDevX":3.0,"fastTop":ft,"fastTpMid":True,"fastTpFix":fm}
    out=[]
    for name,tf,t,top,sym in cases:
        T=ms(t); s=snapshots(cfg,tf,[T],None,sym)[T]
        bx=[b for b in s.live() if b.dir==1 and b.fast and abs(b.top-top)<40]
        out.append(name+": "+(", ".join(f"{b.top:.1f}-{b.z2:.1f} sl{b.sl0:.0f} TP1 {b.tp1:.0f} TP2 {b.tp2:.0f} H{b.H}/L{b.L}" for b in bx) or "없음"))
    print(f"fastTop {ft} fastTpMid 1 fastTpFix {int(fm)}\n  "+"\n  ".join(out))
