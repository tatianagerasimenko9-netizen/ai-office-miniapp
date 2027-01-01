import numpy as np, pandas as pd, datetime as dt
from zoneinfo import ZoneInfo
KY=ZoneInfo("Europe/Kyiv"); FEE=0.0015
b=np.load("lv/BTCUSDT.npy"); bud=pd.DataFrame(dict(d=b[:,0].astype(np.int64)//86400,c=b[:,4])).groupby("d").c.last(); down=(bud<bud.rolling(50).mean())
def run(sym,plan,hold=5,slA=0.5):
    a=np.load(f"lv/{sym}.npy"); t=a[:,0].astype(np.int64); h,l,c=a[:,2],a[:,3],a[:,4]
    ud=pd.DataFrame(dict(d=t//86400,h=h,l=l,c=c)).groupby("d").agg(h=("h","max"),l=("l","min"),c=("c","last"))
    out=[]; busy={1:0,-1:0}; d0=dt.date(2020,3,1)
    while d0<=dt.date(2026,12,26):
        st=int(dt.datetime(d0.year,d0.month,d0.day,8,tzinfo=KY).timestamp()); d0+=dt.timedelta(days=1)
        i0,i1,ie=np.searchsorted(t,[st,st+86400,st+86400*hold])
        if i1-i0<250: continue
        y=ud.loc[:st//86400-1].tail(21); H,L,C=y.h.values,y.l.values,y.c.values
        A=(np.maximum(H[1:],C[:-1])-np.minimum(L[1:],C[:-1]))[-14:].mean(); P=c[i0-1]; dn=bool(down.get(st//86400-1,False))
        for sd in ((-1,) if dn else (1,)):
            if st<busy[sd]: continue
            lvl=H[-20:].max() if sd>0 else L[-20:].min()
            if (sd>0 and P>=lvl) or (sd<0 and P<=lvl): continue
            hit=np.nonzero(h[i0:i1]>=lvl)[0] if sd>0 else np.nonzero(l[i0:i1]<=lvl)[0]
            if not len(hit): continue
            j=i0+hit[0]; risk=slA*A; sl=lvl-sd*risk; f=FEE*lvl/risk
            # plan: список (частка, ціль в ATR або None=по часу); після першого тейка стоп у беззбиток якщо be
            parts=plan["parts"]; be=plan.get("be",False); rem=[list(p) for p in parts]; r=0; cur_sl=sl; ex=t[ie-1]
            for k in range(j,ie):
                if (sd>0 and l[k]<=cur_sl) or (sd<0 and h[k]>=cur_sl):
                    for p in rem: r+=p[0]*sd*(cur_sl-lvl)/risk
                    rem=[]; ex=t[k]; break
                if k==j: continue
                nr=[]
                for p in rem:
                    if p[1] is not None and ((sd>0 and h[k]>=lvl+sd*p[1]*A) or (sd<0 and l[k]<=lvl+sd*p[1]*A)):
                        r+=p[0]*p[1]/slA
                        if be: cur_sl=lvl
                    else: nr.append(p)
                rem=nr
                if not rem: ex=t[k]; break
            for p in rem: r+=p[0]*sd*(c[ie-1]-lvl)/risk
            busy[sd]=ex; out.append((sym,sd,st,r-f))
    return out
PL={"лише по часу 5 дн":{"parts":[(1,None)]},
    "тейк 1 ATR":{"parts":[(1,1.0)]},"тейк 2 ATR":{"parts":[(1,2.0)]},"тейк 3 ATR":{"parts":[(1,3.0)]},
    "½ на 1 ATR, ½ по часу":{"parts":[(.5,1.0),(.5,None)]},
    "½ на 1 ATR + беззбиток, ½ по часу":{"parts":[(.5,1.0),(.5,None)],"be":True},
    "½ на 1 ATR + беззбиток, ½ на 2.5 ATR":{"parts":[(.5,1.0),(.5,2.5)],"be":True},
    "⅓ 1 ATR, ⅓ 2 ATR, ⅓ по часу + беззбиток":{"parts":[(1/3,1.0),(1/3,2.0),(1/3,None)],"be":True}}
for nm,pl in PL.items():
    d=pd.DataFrame(run("BTCUSDT",pl)+run("ETHUSDT",pl),columns=["sym","sd","st","r"]).sort_values("st"); p=10*d.r.values; cum=np.cumsum(p)
    print(f"{nm:42s} n={len(d)} ${p.mean():+.2f}/уг · ${p.sum():+,.0f} · пад ${(cum-np.maximum.accumulate(cum)).min():.0f} · плюс {100*(d.r>0).mean():.0f}% · SHORT ${10*d[d.sd<0].r.mean():+.2f} · по роках "+" ".join(f"{y}:{10*g.r.sum():+.0f}" for y,g in d.groupby(pd.to_datetime(d.st,unit='s').dt.year)),flush=True)
