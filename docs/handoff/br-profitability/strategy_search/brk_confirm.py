# Пробій межі «7 з 10» за трендом BTC: A стоп-ордер одразу; B вхід після закриття 1h за рівнем; C після закриття 1h — лімітка на рівні (ретест, до кінця дня).
# Стоп = рівень ∓0,5 ATR, ½ на рівень ±1 ATR → БЗ, решта 5 днів; ризик рахуємо від фактичного входу; комісія 0,15%. ГІПОТЕЗА.
import numpy as np, pandas as pd, datetime as dt
from zoneinfo import ZoneInfo
KY=ZoneInfo("Europe/Kyiv"); FEE=0.0015
def load(s):
    a=np.load(f"lv/{s}.npy"); t=a[:,0].astype(np.int64); t=t//1000 if t[0]>1e12 else t; return t,a[:,1],a[:,2],a[:,3],a[:,4]
bt,_,_,_,bc=load("BTCUSDT"); bd=pd.Series(bc,index=bt//86400).groupby(level=0).last(); bup=bd>=bd.rolling(50).mean()
def sim(t,h,l,c,j,e,sl,tp,sd,ie):
    risk=abs(e-sl); half=1.0; got=0.0; cur=sl
    for k in range(j,ie):
        if k>j or True:
            if (sd>0 and l[k]<=cur) or (sd<0 and h[k]>=cur): return got+half*sd*(cur-e)/risk-FEE*e/risk
        if half==1.0 and ((sd>0 and h[k]>=tp) or (sd<0 and l[k]<=tp)): got=0.5*abs(tp-e)/risk; half=0.5; cur=e
    return got+half*sd*(c[ie-1]-e)/risk-FEE*e/risk
R=[]
for s in ("BTCUSDT","ETHUSDT"):
    t,o,h,l,c=load(s); ud=pd.DataFrame(dict(d=t//86400,h=h,l=l,c=c)).groupby("d").agg(h=("h","max"),l=("l","min"),c=("c","last"))
    busy={"A":0,"B":0,"C":0}
    for d0 in pd.date_range("2020-04-01","2026-12-24").date:
        st=int(dt.datetime(d0.year,d0.month,d0.day,8,tzinfo=KY).timestamp())
        i0,i1,ie=np.searchsorted(t,[st,st+86400,st+5*86400])
        if i1-i0<250 or ie>=len(t): continue
        y=ud.loc[:st//86400-1].tail(15); H,L,C=y.h.values,y.l.values,y.c.values
        A=(np.maximum(H[1:],C[:-1])-np.minimum(L[1:],C[:-1])).mean(); kb=st//86400-1
        if kb not in bup.index or not A>0: continue
        sd=1 if bup[kb] else -1; P=c[i0-1]; lvl=P+sd*0.6*A; sl=lvl-sd*0.5*A; tp=lvl+sd*A
        hit=np.nonzero(h[i0:i1]>=lvl)[0] if sd>0 else np.nonzero(l[i0:i1]<=lvl)[0]
        if not len(hit): continue
        j=i0+hit[0]
        if st>=busy["A"]: R.append((s,"A",sd,st,sim(t,h,l,c,j,lvl,sl,tp,sd,ie))); busy["A"]=st+86400
        # 1h закриття за рівнем (години від 08:00)
        for k in range(i0+11,i1,12):
            if (c[k]-lvl)*sd>0 and k>=j:
                e=c[k]
                if (e-sl)*sd>0 and st>=busy["B"]: R.append((s,"B",sd,st,sim(t,h,l,c,k+1,e,sl,tp,sd,ie))); busy["B"]=st+86400
                rt=np.nonzero(l[k+1:i1]<=lvl)[0] if sd>0 else np.nonzero(h[k+1:i1]>=lvl)[0]
                if len(rt) and st>=busy["C"]: R.append((s,"C",sd,st,sim(t,h,l,c,k+1+rt[0],lvl,sl,tp,sd,ie))); busy["C"]=st+86400
                break
d=pd.DataFrame(R,columns=["s","v","sd","t","r"]); d["y"]=pd.to_datetime(d.t,unit="s").dt.year
for v,g in d.groupby("v"):
    g=g.sort_values("t"); p=10*g.r.values; cum=np.cumsum(p)
    print(v,len(g),f"${p.mean():+.2f}/уг ${p.sum():+,.0f} пад ${(cum-np.maximum.accumulate(cum)).min():,.0f} LONG {10*g[g.sd>0].r.mean():+.2f} SHORT {10*g[g.sd<0].r.mean():+.2f} |"," ".join(f"{y}:{10*x.r.sum():+.0f}" for y,x in g.groupby("y")))
