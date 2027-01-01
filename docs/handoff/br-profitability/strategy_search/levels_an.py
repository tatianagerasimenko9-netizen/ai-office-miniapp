# Як користуватись ранковими рівнями Офісу (office_morning.day_range) — перевірка на 5-хв свічках BTC/ETH 2020–26. ГІПОТЕЗА.
import numpy as np, pandas as pd, datetime as dt, sys
from zoneinfo import ZoneInfo
KY=ZoneInfo("Europe/Kyiv"); FEE=0.0015
def prep(sym):
    a=np.load(f"lv/{sym}.npy"); t=a[:,0].astype(np.int64); o,h,l,c=a[:,1],a[:,2],a[:,3],a[:,4]
    day=t//86400; ud=pd.DataFrame(dict(d=day,h=h,l=l,c=c,o=o)).groupby("d").agg(h=("h","max"),l=("l","min"),c=("c","last"),o=("o","first"))
    days=[]
    d0=dt.date(2020,3,1)
    while d0<=dt.date(2026,12,30):
        st=int(dt.datetime(d0.year,d0.month,d0.day,8,tzinfo=KY).timestamp()); days.append(st); d0+=dt.timedelta(days=1)
    out=[]
    for st in days:
        i0=np.searchsorted(t,st); i1=np.searchsorted(t,st+86400)
        if i1-i0<250: continue
        ydays=ud.loc[:st//86400-1].tail(21)
        if len(ydays)<21: continue
        H,L,C=ydays.h.values,ydays.l.values,ydays.c.values
        tr=np.maximum(H[1:],C[:-1])-np.minimum(L[1:],C[:-1]); A=tr[-14:].mean()
        P=c[i0-1]
        out.append(dict(st=st,i0=i0,i1=i1,P=P,A=A,yH=H[-1],yL=L[-1],h20=H[-20:].max(),l20=L[-20:].min()))
    return (h,l,c),out
def trade(hlc,i0,i1,side,kind,lvl,sl,tp):
    """kind: 'limit' (вхід коли ціна торкнулась lvl проти руху) або 'stop' (вхід на пробої lvl). Повертає R або None."""
    h,l,c=hlc
    if side<0: touch = np.nonzero(h[i0:i1]>=lvl)[0]
    else: touch = np.nonzero(l[i0:i1]<=lvl)[0] if kind=="limit" else None
    if kind=="stop":
        touch = np.nonzero(h[i0:i1]>=lvl)[0] if side>0 else np.nonzero(l[i0:i1]<=lvl)[0]
    if side<0 and kind=="stop": pass
    if len(touch)==0: return None
    j=i0+touch[0]; e=lvl; risk=abs(e-sl)
    if risk<=0: return None
    # бар входу: якщо зачепив стоп — стоп
    if (side>0 and l[j]<=sl) or (side<0 and h[j]>=sl): return -1-FEE*e/risk
    for k in range(j+1,i1):
        if side>0:
            if l[k]<=sl: return -1-FEE*e/risk
            if tp is not None and h[k]>=tp: return (tp-e)/risk-FEE*e/risk
        else:
            if h[k]>=sl: return -1-FEE*e/risk
            if tp is not None and l[k]<=tp: return (e-tp)/risk-FEE*e/risk
    return side*(c[i1-1]-e)/risk-FEE*e/risk
def setups(d):
    P,A=d["P"],d["A"]; S=[]
    for k,s in ((0.36,0.6),(0.36,1.1),(0.6,1.1),(0.6,1.6),(1.1,1.6),(1.1,2.2)):
        for tn,t in (("до ціни 08:00",0.0),("до 0.36 з іншого боку",-0.36),("до кінця дня",None)):
            nm=f"ВІДБІЙ від ±{k} ATR, стоп ±{s}, ціль {tn}"
            S.append((nm,-1,"limit",P+k*A,P+s*A,None if t is None else P+t*A))
            S.append((nm,1,"limit",P-k*A,P-s*A,None if t is None else P-t*A))
    for k in (0.36,0.6,1.1):
        for sn,s in (("стоп на ціні 08:00",0.0),("стоп половина",k/2)):
            for tn,t in (("ціль +0.6 далі",k+0.6),("ціль +1.1 далі",k+1.1),("до кінця дня",None)):
                nm=f"ПРОБІЙ ±{k} ATR, {sn}, {tn}"
                S.append((nm,1,"stop",P+k*A,P+s*A,None if t is None else P+t*A))
                S.append((nm,-1,"stop",P-k*A,P-s*A,None if t is None else P-t*A))
    for nmL,hi,lo,far in (("учорашній макс/мін",d["yH"],d["yL"],False),("20-денний макс/мін",d["h20"],d["l20"],True)):
        for sx in (0.25,0.5):
            for tn,tt in (("до ціни 08:00","P"),("до кінця дня",None)):
                if hi>P: S.append((f"ВІДБІЙ від {nmL}, стоп +{sx} ATR, ціль {tn}",-1,"limit",hi,hi+sx*A,P if tt else None))
                if lo<P: S.append((f"ВІДБІЙ від {nmL}, стоп +{sx} ATR, ціль {tn}",1,"limit",lo,lo-sx*A,P if tt else None))
                if hi>P: S.append((f"ПРОБІЙ {nmL}, стоп −{sx} ATR, ціль {'+0.6 ATR' if tt else 'до кінця дня'}",1,"stop",hi,hi-sx*A,hi+0.6*A if tt else None))
                if lo<P: S.append((f"ПРОБІЙ {nmL}, стоп −{sx} ATR, ціль {'+0.6 ATR' if tt else 'до кінця дня'}",-1,"stop",lo,lo+sx*A,lo-0.6*A if tt else None))
    return S
rows=[]
for sym in ("BTCUSDT","ETHUSDT"):
    hlc,days=prep(sym); print(sym,len(days),"днів",flush=True)
    for d in days:
        for nm,sd,kind,lvl,sl,tp in setups(d):
            r=trade(hlc,d["i0"],d["i1"],sd,kind,lvl,sl,tp)
            if r is not None: rows.append((nm,sym,"LONG" if sd>0 else "SHORT",d["st"],r))
df=pd.DataFrame(rows,columns=["nm","sym","side","st","r"]); df["yr"]=pd.to_datetime(df.st,unit="s").dt.year
df.to_pickle("lv/trades.pkl")
def dd(x):
    cum=np.cumsum(x); return (cum-np.maximum.accumulate(cum)).min()
res=[]
for nm,g in df.groupby("nm"):
    g=g.sort_values("st"); p=10*g.r.values
    y={yr:10*gg.r.sum() for yr,gg in g.groupby("yr")}
    a=g[g.st<pd.Timestamp("2023-07-01").timestamp()]; b=g[g.st>=pd.Timestamp("2023-07-01").timestamp()]
    res.append(dict(nm=nm,n=len(g),per=p.mean(),tot=p.sum(),dd=dd(p),win=(g.r>0).mean(),h1=10*a.r.mean(),h2=10*b.r.mean(),
        btc=10*g[g.sym=="BTCUSDT"].r.mean(),eth=10*g[g.sym=="ETHUSDT"].r.mean(),lg=10*g[g.side=="LONG"].r.mean(),sh=10*g[g.side=="SHORT"].r.mean(),
        y=" ".join(f"{k}:{v:+.0f}" for k,v in y.items()), negy=sum(v<0 for v in y.values())))
R=pd.DataFrame(res).sort_values("per",ascending=False)
pd.set_option("display.width",250); pd.set_option("display.max_colwidth",70); pd.set_option("display.max_rows",300)
print(R[["nm","n","per","tot","dd","win","h1","h2","btc","eth","lg","sh","negy"]].round(2).to_string(index=False))
print("\nНАЙКРАЩІ 12 по роках:")
for _,x in R.head(12).iterrows(): print(" ",x.nm,"|",x.y)
