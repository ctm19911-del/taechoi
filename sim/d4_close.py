import sys; sys.path.insert(0,'/home/user/cuong/sim')
from startexp import BEST; from cuong import Sim, load, iso, ms
PC=int(sys.argv[1]) if len(sys.argv)>1 else 0
T=ms("2026-12-11T14:09:07Z"); bars=load("60","BTCX")
def run(X):
    s=Sim({**BEST,"ovlFast":True,"zzDevX":3.0,"posCool":PC},60)
    for b in bars:
        if b[0]>T: break
        s.step(*b)
        if X and b[0]==X:
            for o in list(s.act)+list(s.pool):
                if o is not None and not o.done and o.dir==-1 and abs(o.top-51409.5)<2:
                    o.done=True; s.posSt=[0,s.bi]
    sn=s.snapshot(); o=sn["long"]; sh=sn["short"]
    big=[x for x in list(s.live())+list(s.ended) if abs(x.H-51104.4)<0.5 and abs(x.L-46182.9)<0.5 and x.dir==1 and not x.fast]
    return (f"L {o['top']:.0f}-{o['bot']:.0f} f{o['fills']} m{o['mode']}" if o else "L -")+(f" | S {sh['top']:.0f} f{sh['fills']} m{sh['mode']}" if sh else " | S -")+" | N:"+",".join(f"{x.top:.0f} f{x.fills} done{int(x.done)} {getattr(x,'endTxt','')}" for x in big)
print("none", run(None))
t=ms("2026-12-10T08:00:00Z")
while t<=ms("2026-12-11T14:00:00Z"):
    print(iso(t), run(t)); t+=3600000*(1 if ms("2026-12-10T16:00:00Z")<=t<ms("2026-12-11T01:00:00Z") else 3)
