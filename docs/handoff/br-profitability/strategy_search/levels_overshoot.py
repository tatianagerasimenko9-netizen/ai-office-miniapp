# Наскільки ціна заходить за рівень / не доходить / повертається. BTC+ETH 2020–26, день 08:00→08:00 Київ. В ATR(14) і %.
import numpy as np, pandas as pd, datetime as dt
from zoneinfo import ZoneInfo
KY=ZoneInfo("Europe/Kyiv"); R=[]
for sym in ("BTCUSDT","ETHUSDT"):
    a=np.load(f"lv/{sym}.npy"); t=a[:,0].astype(np.int64); h,l,c=a[:,2],a[:,3],a[:,4]
    ud=pd.DataFrame(dict(d=t//86400,h=h,l=l,c=c)).groupby("d").agg(h=("h","max"),l=("l","min"),c=("c","last"))
    d0=dt.date(2020,3,1)
    while d0<=dt.date(2026,12,26):
        st=int(dt.datetime(d0.year,d0.month,d0.day,8,tzinfo=KY).timestamp()); d0+=dt.timedelta(days=1)
        i0,i1,i5=np.searchsorted(t,[st,st+86400,st+5*86400])
        if i1-i0<250: continue
        y=ud.loc[:st//86400-1].tail(21); H,L,C=y.h.values,y.l.values,y.c.values
        A=(np.maximum(H[1:],C[:-1])-np.minimum(L[1:],C[:-1]))[-14:].mean(); P=c[i0-1]
        dh,dl,dc=h[i0:i1].max(),l[i0:i1].min(),c[i1-1]
        lv={"+0.6 ATR":P+0.6*A,"−0.6 ATR":P-0.6*A,"+1.1 ATR":P+1.1*A,"−1.1 ATR":P-1.1*A,"учорашній макс":H[-1],"учорашній мін":L[-1],"20-денний макс":H[-20:].max(),"20-денний мін":L[-20:].min()}
        for nm,v in lv.items():
            up = ("+" in nm) or ("макс" in nm)
            if (up and v<=P) or ((not up) and v>=P): continue
            if up:
                reach=dh>=v; over=(dh-v)/A; short=(v-dh)/A; back=float(dc<v)
                # після дотику: як далеко проти (назад) до кінця дня, і як далеко далі за 5 днів
                j=i0+np.argmax(h[i0:i1]>=v) if reach else None
                mae=(v-l[j:i1].min())/A if reach else np.nan; mfe5=(h[j:i5].max()-v)/A if reach else np.nan
            else:
                reach=dl<=v; over=(v-dl)/A; short=(dl-v)/A; back=float(dc>v)
                j=i0+np.argmax(l[i0:i1]<=v) if reach else None
                mae=(h[j:i1].max()-v)/A if reach else np.nan; mfe5=(v-l[j:i5].min())/A if reach else np.nan
            R.append((nm,sym,reach,over if reach else np.nan,short if not reach else np.nan,back if reach else np.nan,mae,mfe5,A/P))
d=pd.DataFrame(R,columns=["nm","sym","reach","over","short","back","mae","mfe5","atrp"]); d["back"]=d.back.astype(float); d["reach"]=d.reach.astype(bool)
q=lambda s,p: s.quantile(p)
print(f"ATR у відсотках ціни (медіана): BTC {100*d[d.sym=='BTCUSDT'].atrp.median():.1f}, ETH {100*d[d.sym=='ETHUSDT'].atrp.median():.1f}")
for nm in ["+0.6 ATR","−0.6 ATR","+1.1 ATR","−1.1 ATR","учорашній макс","учорашній мін","20-денний макс","20-денний мін"]:
    g=d[d.nm==nm]; r=g[g.reach]; n=g[~g.reach]
    print(f"\n{nm}: днів {len(g)} · торкнулись {100*g.reach.mean():.0f}%")
    print(f"  коли торкнулись — зайшли за рівень: половина ≤{q(r.over,.5):.2f} ATR · 3/4 ≤{q(r.over,.75):.2f} · 9/10 ≤{q(r.over,.9):.2f} · ледь (≤0.1 ATR) {100*(r.over<=0.1).mean():.0f}% · понад 0.5 ATR {100*(r.over>0.5).mean():.0f}%")
    print(f"  закрили день назад (хибний виліт) {100*r.back.mean():.0f}% · закрили за рівнем {100*(1-r.back.mean()):.0f}%")
    print(f"  після дотику ціна ходила НАЗАД проти пробою (до кінця дня): половина ≤{q(r.mae,.5):.2f} ATR · 3/4 ≤{q(r.mae,.75):.2f} · 9/10 ≤{q(r.mae,.9):.2f}")
    print(f"  після дотику пройшла ДАЛІ за 5 днів: половина ≥{q(r.mfe5,.5):.2f} ATR · 1/4 ≥{q(r.mfe5,.75):.2f} · 1/10 ≥{q(r.mfe5,.9):.2f}")
    print(f"  коли НЕ торкнулись — не дійшли: половина ≤{q(n.short,.5):.2f} ATR · 1/4 ≤{q(n.short,.25):.2f} · «майже» (≤0.1 ATR) {100*(n.short<=0.1).mean():.0f}%")
