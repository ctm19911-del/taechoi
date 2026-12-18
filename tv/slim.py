import re,sys
src=open('cuong_v99.pine').read().split('\n')
keep={'useXL','snapT','onePos','useArm','noTake','useHtf','htf1','htf2','htf3','regenHi','hurryN','in1m','hurry1mN'}
over={'useZigzag':'true','useXL':'true','needOvl':'false','useRange':'false','showProv':'false','regenLen':'10'}
def firstarg(s,i):
    d=0;j=i
    while True:
        ch=s[j]
        if ch in '([':d+=1
        elif ch in ')]':
            if d==0:return s[i:j],j
            d-=1
        elif ch==',' and d==0:return s[i:j],j
        elif ch=='"':
            j=s.index('"',j+1)
        j+=1
out=[];ids=[]
for ln in src:
    m=re.match(r'^(\w+)(\s*)=\s*input\.(\w+)\(',ln)
    if m:
        name=m.group(1)
        if name in keep:
            if name in over: ln=re.sub(r'input\.(\w+)\(([^,]+),',lambda mm:f'input.{mm.group(1)}({over[name]},',ln,1)
            ids.append(name);out.append(ln);continue
        st=m.end();arg,end=firstarg(ln,st)
        # find matching close paren of input(
        d=0;k=st
        while True:
            ch=ln[k]
            if ch=='"':k=ln.index('"',k+1)
            elif ch=='(':d+=1
            elif ch==')':
                if d==0:break
                d-=1
            k+=1
        val=over.get(name,arg.strip())
        ln=ln[:m.start(3)-6]+val+ln[k+1:]
        out.append(ln);continue
    pm=re.match(r'^plot\((sv|hv|tr|tr2)?',ln)
    if ln.startswith('plot('):
        mm=re.match(r'^plot\(sv\.get\((\d+)\)',ln)
        if not(mm and int(mm.group(1))<=19): ln='//'+ln
    out.append(ln)
open(sys.argv[1],'w').write('\n'.join(out))
for i,n in enumerate(ids):print(f'in_{i}',n)
