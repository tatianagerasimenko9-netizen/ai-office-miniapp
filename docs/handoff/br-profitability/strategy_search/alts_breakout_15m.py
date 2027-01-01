# Два пробої з ранкового плану на 42 монетах бота, 1h-свічки, день 08:00→08:00 Київ, за трендом BTC (MA50).
# Вхід стоп-ордером на рівні; стоп 0,5 ATR; ½ на +1 ATR і стоп у вхід; решта — 5 днів. Якщо в годину входу зачеплено стоп — стоп. ГІПОТЕЗА.
import numpy as np, pandas as pd, datetime as dt, os
from zoneinfo import ZoneInfo
KY=ZoneInfo("Europe/Kyiv"); FEE=0.0015
SY=open("syms.txt").read().split(",")
def load(s):
    a=np.load(f"h1/{s}_15.npy"); t=a[:,0].astype(np.int64); return t,a[:,1],a[:,2],a[:,3],a[:,4]
bt,_,_,_,bc=load("BTCUSDT"); bud=pd.Series(bc,index=bt//86400).groupby(level=0).last(); bup=(bud>=bud.rolling(50).mean())
STARTS=[int(dt.datetime(d.year,d.month,d.day,8,tzinfo=KY).timestamp()) for d in pd.date_range("2022-03-01","2026-12-26").date]
res=[]
for s in SY:
    if not os.path.exists(f"h1/{s}_15.npy"): continue
    t,o,h,l,c=load(s)
    ud=pd.DataFrame(dict(d=t//86400,h=h,l=l,c=c)).groupby("d").agg(h=("h","max"),l=("l","min"),c=("c","last"))
    for kind in ("near","far"):
        busy=0
        for st in STARTS:
            if st<busy: continue
            i0,i1,ie=np.searchsorted(t,[st,st+86400,st+5*86400])
            if i1-i0<80 or ie>=len(t) or i0==0: continue
            y=ud.loc[:st//86400-1].tail(21)
            if len(y)<21: continue
            H,L,C=y.h.values,y.l.values,y.c.values; A=(np.maximum(H[1:],C[:-1])-np.minimum(L[1:],C[:-1]))[-14:].mean()
            if not A>0: continue
            kb=st//86400-1
            if kb not in bup.index or pd.isna(bup[kb]): continue
            sd=1 if bup[kb] else -1; P=c[i0-1]
            lvl=P+sd*0.6*A if kind=="near" else (H[-20:].max() if sd>0 else L[-20:].min())
            if (lvl-P)*sd<=0: continue
            hit=np.nonzero(h[i0:i1]>=lvl)[0] if sd>0 else np.nonzero(l[i0:i1]<=lvl)[0]
            if not len(hit): continue
            j=i0+hit[0]; risk=0.5*A; sl=lvl-sd*risk; tp=lvl+sd*A; f=FEE*lvl/risk
            half=1.0; got=0.0; cur=sl; r=None
            for k in range(j,ie):
                if (sd>0 and l[k]<=cur) or (sd<0 and h[k]>=cur): r=got+half*sd*(cur-lvl)/risk; busy=t[k]; break
                if k>j and half==1.0 and ((sd>0 and h[k]>=tp) or (sd<0 and l[k]<=tp)): got=1.0; half=0.5; cur=lvl
            if r is None: r=got+half*sd*(c[ie-1]-lvl)/risk; busy=t[ie-1]
            res.append((s,kind,sd,st,r-f))
d=pd.DataFrame(res,columns=["sym","kind","sd","t","r"]); d["y"]=pd.to_datetime(d.t,unit="s").dt.year
d.to_pickle("alt15.pkl")
for kind in ("near","far"):
    for grp,m in (("BTC+ETH",d.sym.isin(["BTCUSDT","ETHUSDT"])),("альти",~d.sym.isin(["BTCUSDT","ETHUSDT"]))):
        g=d[(d.kind==kind)&m].sort_values("t"); p=10*g.r.values; cum=np.cumsum(p)
        print(f"{kind:4s} {grp:8s} n={len(g)} ${p.mean():+.2f}/уг · ${p.sum():+,.0f} · пад ${(cum-np.maximum.accumulate(cum)).min():,.0f} · LONG ${10*g[g.sd>0].r.mean():+.2f}({(g.sd>0).sum()}) SHORT ${10*g[g.sd<0].r.mean():+.2f}({(g.sd<0).sum()}) · "+" ".join(f"{y}:{10*x.r.sum():+.0f}" for y,x in g.groupby("y")))
a=d[~d.sym.isin(["BTCUSDT","ETHUSDT"])]
for kind in ("near","far"):
    pm=a[a.kind==kind].groupby("sym").r.sum(); print(kind,"альти: монет у плюсі",(pm>0).sum(),"з",len(pm))
