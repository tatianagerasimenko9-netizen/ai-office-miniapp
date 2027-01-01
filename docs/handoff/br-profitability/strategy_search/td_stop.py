# ІНТРАДЕЙ: інший стоп при тих самих $10 ризику і тій самій цілі. ГІПОТЕЗА.
import numpy as np, pandas as pd
exec(open("td_re.py").read().split("rows=[]")[0])
V={"S0 як зараз":None,"мін 1,0%":"f10","мін 1,2%":"f12","×1,5":1.5,"×2":2.0,"мін 0,6%":"f6","мін 0,8%":"f8","за вершиною 2 год":"sw8","за вершиною 4 год":"sw16"}
rows=[]
for s,G in TDS.groupby("sym"):
    t,h,l,c=C[s]; busy=0
    for q in G.sort_values("ts").itertuples(index=False):
        if q.ts<busy: continue
        i=int(np.searchsorted(t,q.ts))
        if i>=len(t)-2 or i<20 or abs(t[i]-q.ts)>900: continue
        sd=int(q.side); d0=abs(q.e-q.sl); rp0=d0/q.e
        rec=dict(sym=s,side=sd,ts=q.ts,rp=rp0)
        for nm,v in V.items():
            if v is None: d=d0
            elif isinstance(v,float): d=d0*v
            elif v.startswith("f"): d=max(d0,q.e*int(v[1:])/1000)
            else:
                k=int(v[2:]); ext=(h[i-k:i].max()-q.e) if sd<0 else (q.e-l[i-k:i].min()); d=max(d0,ext+0.0005*q.e)
            sl=q.e-sd*d
            R,how,jx=walk(h,l,c,i,192,sd,q.e,sl,q.tp)
            rec[nm]=10*(R-cost(how,d/q.e)); rec[nm+"_w"]=how=="tp"
            if nm=="S0 як зараз": busy=t[min(len(t)-1,jx)]
        rows.append(rec)
TD=pd.DataFrame(rows); TD["y"]=pd.to_datetime(TD.ts,unit="s").dt.year
TD["b24s"]=[TD.side[k]*bch(x,24) for k,x in enumerate(TD.ts)]
TD["hr"]=TD.groupby([TD.ts//3600,TD.side]).sym.transform("size")
TD["btceth"]=TD.groupby([TD.ts//3600,TD.side]).sym.transform(lambda x:int({"BTCUSDT","ETHUSDT"}<=set(x)))
base=TD[(TD.b24s>-2)&(TD.hr<4)&(TD.btceth==0)].sort_values("ts")
for lab,S in (("надіслані зараз (стоп >0,3%)",base[base.rp>0.003]),("усі, разом з приглушеними ≤0,3%",base)):
    print(lab,len(S))
    for nm in V:
        p=S[nm].values; cum=np.cumsum(p)
        print(f"  {nm:18s} ${p.sum():+7,.0f} ${p.mean():+.2f}/уг до цілі {100*S[nm+'_w'].mean():.0f}% пад ${(cum-np.maximum.accumulate(cum)).min():,.0f} |"," ".join(f"{y}:{S[S.y==y][nm].sum():+.0f}" for y in sorted(S.y.unique())))
