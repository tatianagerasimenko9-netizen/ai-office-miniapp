# Близькі до ціни рівні огляду, лише за трендом BTC (MA50): SHORT під MA50 / LONG над. ГІПОТЕЗА.
import numpy as np, pandas as pd, datetime as dt
from zoneinfo import ZoneInfo
KY=ZoneInfo("Europe/Kyiv"); FEE=0.0015
b=np.load("lv/BTCUSDT.npy"); bud=pd.DataFrame(dict(d=b[:,0].astype(np.int64)//86400,c=b[:,4])).groupby("d").c.last(); down=(bud<bud.rolling(50).mean())
D={}
for sym in ("BTCUSDT","ETHUSDT"):
    a=np.load(f"lv/{sym}.npy"); t=a[:,0].astype(np.int64)
    ud=pd.DataFrame(dict(d=t//86400,h=a[:,2],l=a[:,3],c=a[:,4])).groupby("d").agg(h=("h","max"),l=("l","min"),c=("c","last"))
    D[sym]=(t,a[:,2],a[:,3],a[:,4],ud)
def run(lvfn,slfn,hold,half_be=False):
    out=[]
    for sym,(t,h,l,c,ud) in D.items():
        d0=dt.date(2020,3,1); busy=0
        while d0<=dt.date(2026,12,26):
            st=int(dt.datetime(d0.year,d0.month,d0.day,8,tzinfo=KY).timestamp()); d0+=dt.timedelta(days=1)
            i0,i1,ie=np.searchsorted(t,[st,st+86400,st+86400*hold])
            if i1-i0<250 or st<busy: continue
            y=ud.loc[:st//86400-1].tail(21); H,L,C=y.h.values,y.l.values,y.c.values
            A=(np.maximum(H[1:],C[:-1])-np.minimum(L[1:],C[:-1]))[-14:].mean(); P=c[i0-1]
            sd=-1 if bool(down.get(st//86400-1,False)) else 1
            lvl=lvfn(P,A,H,L,sd)
            if (sd>0 and lvl<=P) or (sd<0 and lvl>=P): continue
            hit=np.nonzero(h[i0:i1]>=lvl)[0] if sd>0 else np.nonzero(l[i0:i1]<=lvl)[0]
            if not len(hit): continue
            j=i0+hit[0]; sl=slfn(P,A,lvl,sd); risk=abs(lvl-sl)
            if risk<=0: continue
            f=FEE*lvl/risk; r=None; cur=sl; half=1.0; got=0; tp=lvl+sd*A
            for k in range(j,ie):
                if (sd>0 and l[k]<=cur) or (sd<0 and h[k]>=cur): r=got+half*sd*(cur-lvl)/risk; busy=t[k]; break
                if half_be and half==1.0 and k>j and ((sd>0 and h[k]>=tp) or (sd<0 and l[k]<=tp)): got=0.5*A/risk; half=0.5; cur=lvl
            if r is None: r=got+half*sd*(c[ie-1]-lvl)/risk; busy=t[ie-1]
            out.append((sym,sd,st,r-f))
    d=pd.DataFrame(out,columns=["sym","sd","st","r"]).sort_values("st"); return d
V={"вчорашній мін/макс":lambda P,A,H,L,sd: H[-1] if sd>0 else L[-1],
   "межа 7 з 10 (±0.6 ATR від 08:00)":lambda P,A,H,L,sd: P+sd*0.6*A,
   "межа 9 з 10 (±1.1 ATR від 08:00)":lambda P,A,H,L,sd: P+sd*1.1*A}
S={"стоп 0.5 ATR":lambda P,A,lvl,sd: lvl-sd*0.5*A,"стоп на ціні 08:00":lambda P,A,lvl,sd: P}
for vn,vf in V.items():
    for sn,sf in S.items():
        for hold in (1,5):
            for hb in (False,True):
                d=run(vf,sf,hold,hb); p=10*d.r.values; cum=np.cumsum(p)
                print(f"{vn} · {sn} · {hold} дн{' · ½ на 1 ATR+БЗ' if hb else ''}: n={len(d)} ${p.mean():+.2f}/уг · ${p.sum():+,.0f} · пад ${(cum-np.maximum.accumulate(cum)).min():.0f} · SHORT ${10*d[d.sd<0].r.mean():+.2f}({(d.sd<0).sum()}) · "+" ".join(f"{y}:{10*g.r.sum():+.0f}" for y,g in d.groupby(pd.to_datetime(d.st,unit='s').dt.year)),flush=True)
