# Деталі: пробій N-денного макс/мін (Дончіан, ЗОВНІШНЄ; рівень «20-денний» — з ранкового огляду Офісу). ГІПОТЕЗА.
import numpy as np, pandas as pd, datetime as dt
from zoneinfo import ZoneInfo
KY=ZoneInfo("Europe/Kyiv")
def run(sym,N,slA,hold,fee=0.0015,sides=(1,-1)):
    a=np.load(f"lv/{sym}.npy"); t=a[:,0].astype(np.int64); h,l,c=a[:,2],a[:,3],a[:,4]
    ud=pd.DataFrame(dict(d=t//86400,h=h,l=l,c=c)).groupby("d").agg(h=("h","max"),l=("l","min"),c=("c","last"))
    out=[]; d0=dt.date(2020,3,1); busy={1:0,-1:0}
    while d0<=dt.date(2026,12,30):
        st=int(dt.datetime(d0.year,d0.month,d0.day,8,tzinfo=KY).timestamp()); d0+=dt.timedelta(days=1)
        i0=np.searchsorted(t,st); i1=np.searchsorted(t,st+86400); iend=np.searchsorted(t,st+86400*hold)
        if i1-i0<250 or iend>=len(t): continue
        y=ud.loc[:st//86400-1].tail(max(N,15)+1)
        if len(y)<max(N,15)+1: continue
        H,L,C=y.h.values,y.l.values,y.c.values; tr=np.maximum(H[1:],C[:-1])-np.minimum(L[1:],C[:-1]); A=tr[-14:].mean()
        hi,lo=H[-N:].max(),L[-N:].min(); P=c[i0-1]
        for sd in sides:
            if st<busy[sd]: continue
            lvl=hi if sd>0 else lo
            if (sd>0 and P>=hi) or (sd<0 and P<=lo): continue
            hit=np.nonzero(h[i0:i1]>=lvl)[0] if sd>0 else np.nonzero(l[i0:i1]<=lvl)[0]
            if not len(hit): continue
            j=i0+hit[0]; sl=lvl-sd*slA*A; risk=slA*A; f=fee*lvl/risk; r=None
            seg_l=l[j:iend]; seg_h=h[j:iend]
            stop=np.nonzero(seg_l<=sl)[0] if sd>0 else np.nonzero(seg_h>=sl)[0]
            if len(stop): r=-1-f; ex=t[j+stop[0]]
            else: r=sd*(c[iend-1]-lvl)/risk-f; ex=t[iend-1]
            busy[sd]=ex
            out.append((sym,sd,st,r,A/lvl))
    return out
def rep(nm,rows):
    d=pd.DataFrame(rows,columns=["sym","sd","st","r","atrp"]).sort_values("st"); p=10*d.r.values; cum=np.cumsum(p)
    y=" ".join(f"{k}:{10*g.r.sum():+.0f}" for k,g in d.groupby(pd.to_datetime(d.st,unit="s").dt.year))
    mid=pd.Timestamp("2023-07-01").timestamp()
    print(f"{nm:45s} n={len(d):4d} ${p.mean():+.2f}/уг · ${p.sum():+,.0f} · пад ${(cum-np.maximum.accumulate(cum)).min():,.0f} · плюс {100*(d.r>0).mean():.0f}% · 1пол {10*d[d.st<mid].r.mean():+.2f} 2пол {10*d[d.st>=mid].r.mean():+.2f} · BTC {10*d[d.sym=='BTCUSDT'].r.mean():+.2f} ETH {10*d[d.sym=='ETHUSDT'].r.mean():+.2f} · L {10*d[d.sd>0].r.mean():+.2f} S {10*d[d.sd<0].r.mean():+.2f} | {y}",flush=True)
    return d
import sys
for N in (10,20,55):
    for slA in (0.5,0.75,1.0):
        for hold in (1,2,3,5):
            rows=run("BTCUSDT",N,slA,hold)+run("ETHUSDT",N,slA,hold)
            d=rep(f"{N}-денний, стоп {slA} ATR, тримати {hold} дн",rows)
            if N==20 and slA==0.5 and hold==1: d.to_pickle("lv/d20.pkl")
