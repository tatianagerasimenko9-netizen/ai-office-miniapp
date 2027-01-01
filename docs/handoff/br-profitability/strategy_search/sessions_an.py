# Сесії Азія / Лондон / Нью-Йорк на BTC/ETH 5-хв 2020–26. ЗОВНІШНЄ (загальновідомі сесійні моделі), пороги — ГІПОТЕЗА.
import numpy as np, pandas as pd, datetime as dt
from zoneinfo import ZoneInfo
LON=ZoneInfo("Europe/London"); NY=ZoneInfo("America/New_York"); FEE=0.0015
def ts(d,h,m,tz): return int(dt.datetime(d.year,d.month,d.day,h,m,tzinfo=tz).timestamp())
def walk(h,l,c,j0,i1,side,e,sl,tp):
    risk=abs(e-sl)
    if risk<=0: return None
    f=FEE*e/risk
    if (side>0 and l[j0]<=sl) or (side<0 and h[j0]>=sl): return -1-f
    for k in range(j0+1,i1):
        if side>0:
            if l[k]<=sl: return -1-f
            if tp is not None and h[k]>=tp: return (tp-e)/risk-f
        else:
            if h[k]>=sl: return -1-f
            if tp is not None and l[k]<=tp: return (e-tp)/risk-f
    return side*(c[i1-1]-e)/risk-f
rows=[]; sess=[]
for sym in ("BTCUSDT","ETHUSDT"):
    a=np.load(f"lv/{sym}.npy"); t=a[:,0].astype(np.int64); o,h,l,c=a[:,1],a[:,2],a[:,3],a[:,4]
    I=lambda x: int(np.searchsorted(t,x))
    d=dt.date(2020,1,2)
    while d<=dt.date(2026,12,30):
        a0=ts(d,0,0,dt.timezone.utc); lo=ts(d,8,0,LON); ny=ts(d,9,30,NY); ny30=ts(d,10,0,NY); nyc=ts(d,16,0,NY)
        ia,il,iny,in30,inc=I(a0),I(lo),I(ny),I(ny30),I(nyc)
        if inc-ia<200 or d.weekday()>=7: d+=dt.timedelta(days=1); continue
        AH,AL=h[ia:il].max(),l[ia:il].min(); AR=AH-AL; AM=(AH+AL)/2
        st=a0; wd=d.weekday()
        # статистика сесій
        pa,pl,pn=c[il-1]/o[ia]-1, c[iny-1]/c[il-1]-1, c[inc-1]/c[iny-1]-1
        sess.append((sym,st,wd,pa,pl,pn,h[il:iny].max(),l[il:iny].min(),c[il-1],c[iny-1]))
        def add(nm,side,r):
            if r is not None: rows.append((nm,sym,"LONG" if side>0 else "SHORT",st,wd,r))
        # S1 пробій Азії після відкриття Лондона (до закриття NY)
        for sn,slL,slS in (("стоп за іншим краєм Азії",AL,AH),("стоп у середині Азії",AM,AM)):
            for tn,m in (("ціль 1R",1),("ціль 2R",2),("до закриття NY",None)):
                for side,lvl,sl in ((1,AH,slL),(-1,AL,slS)):
                    hit=np.nonzero(h[il:inc]>=lvl)[0] if side>0 else np.nonzero(l[il:inc]<=lvl)[0]
                    if len(hit):
                        j=il+hit[0]; risk=abs(lvl-sl); tp=None if m is None else lvl+side*m*risk
                        add(f"S1 ПРОБІЙ АЗІЇ в Лондон/NY, {sn}, {tn}",side,walk(h,l,c,j,inc,side,lvl,sl,tp))
        # S2 хибний виліт за Азію: лімітка за краєм, ціль — середина Азії
        for f,s in ((0.1,0.5),(0.25,0.75),(0.5,1.0)):
            for side,lvl,sl in ((-1,AH+f*AR,AH+s*AR),(1,AL-f*AR,AL-s*AR)):
                hit=np.nonzero(h[il:inc]>=lvl)[0] if side<0 else np.nonzero(l[il:inc]<=lvl)[0]
                if len(hit):
                    j=il+hit[0]
                    add(f"S2 ВІДБІЙ за краєм Азії +{f} діап., стоп +{s}, ціль середина Азії",side,walk(h,l,c,j,inc,side,lvl,sl,AM))
                    add(f"S2 ВІДБІЙ за краєм Азії +{f} діап., стоп +{s}, ціль протилежний край Азії",side,walk(h,l,c,j,inc,side,lvl,sl,AL if side<0 else AH))
        # S3 пробій перших 30 хв NY
        OH,OL=h[iny:in30].max(),l[iny:in30].min()
        for tn,m in (("ціль 1R",1),("ціль 2R",2),("до 16:00 NY",None)):
            for side,lvl,sl in ((1,OH,OL),(-1,OL,OH)):
                hit=np.nonzero(h[in30:inc]>=lvl)[0] if side>0 else np.nonzero(l[in30:inc]<=lvl)[0]
                if len(hit):
                    j=in30+hit[0]; risk=abs(lvl-sl); tp=None if m is None else lvl+side*m*risk
                    add(f"S3 ПРОБІЙ перших 30 хв NY, стоп за іншим краєм, {tn}",side,walk(h,l,c,j,inc,side,lvl,sl,tp))
        # S4 NY проти руху Лондона / за рухом: вхід на відкритті NY, стоп за екстремумом Лондона
        LH,LL=h[il:iny].max(),l[il:iny].min(); e=c[iny-1]
        if pl!=0:
            for tn,m in (("ціль 1R",1),("до 16:00 NY",None)):
                side=-1 if pl>0 else 1; sl=LH if side<0 else LL
                if abs(e-sl)>0: add(f"S4 NY ПРОТИ руху Лондона, стоп за екстремумом Лондона, {tn}",side,walk(h,l,c,iny,inc,side,e,sl,None if m is None else e+side*m*abs(e-sl)))
                side2=-side; sl2=LL if side2>0 else LH
                if abs(e-sl2)>0: add(f"S4 NY ЗА рухом Лондона, стоп за іншим екстремумом Лондона, {tn}",side2,walk(h,l,c,iny,inc,side2,e,sl2,None if m is None else e+side2*m*abs(e-sl2)))
        d+=dt.timedelta(days=1)
df=pd.DataFrame(rows,columns=["nm","sym","side","st","wd","r"]); df["yr"]=pd.to_datetime(df.st,unit="s").dt.year
S=pd.DataFrame(sess,columns=["sym","st","wd","pa","pl","pn","LH","LL","cl","cn"]); S["yr"]=pd.to_datetime(S.st,unit="s").dt.year
df.to_pickle("lv/ss_trades.pkl"); S.to_pickle("lv/ss_sess.pkl")
print("=== НАПРЯМ СЕСІЙ (середній хід %, частка днів угору) ===")
for k,nm in (("pa","Азія"),("pl","Лондон"),("pn","Нью-Йорк")):
    print(f" {nm}: середнє {S[k].mean()*100:+.3f}% · угору {100*(S[k]>0).mean():.0f}% · по роках " + " ".join(f"{y}:{g[k].mean()*100:+.2f}%" for y,g in S.groupby("yr")))
print(" по днях тижня (NY, угору %):", " ".join(f"{w}:{100*(g.pn>0).mean():.0f}%" for w,g in S.groupby("wd")))
same=(np.sign(S.pl)==np.sign(S.pn)).mean(); print(f" NY у той самий бік, що Лондон: {100*same:.0f}% днів")
for q in (0.5,0.8):
    th=S.pl.abs().quantile(q); m=S.pl.abs()>=th; print(f"  коли Лондон сильний (топ {int(100-q*100)}%, ≥{th*100:.2f}%): NY у той самий бік {100*(np.sign(S.pl[m])==np.sign(S.pn[m])).mean():.0f}%")
def dd(x): cum=np.cumsum(x); return (cum-np.maximum.accumulate(cum)).min()
res=[]
for nm,g in df.groupby("nm"):
    g=g.sort_values("st"); p=10*g.r.values; y={yr:10*gg.r.sum() for yr,gg in g.groupby("yr")}
    mid=pd.Timestamp("2023-07-01").timestamp()
    res.append(dict(nm=nm,n=len(g),per=p.mean(),tot=p.sum(),dd=dd(p),win=(g.r>0).mean(),h1=10*g[g.st<mid].r.mean(),h2=10*g[g.st>=mid].r.mean(),
        btc=10*g[g.sym=="BTCUSDT"].r.mean(),eth=10*g[g.sym=="ETHUSDT"].r.mean(),lg=10*g[g.side=="LONG"].r.mean(),sh=10*g[g.side=="SHORT"].r.mean(),
        negy=sum(v<0 for v in y.values()),y=" ".join(f"{k}:{v:+.0f}" for k,v in y.items())))
R=pd.DataFrame(res).sort_values("per",ascending=False)
pd.set_option("display.width",250); pd.set_option("display.max_colwidth",80); pd.set_option("display.max_rows",300)
print(R[["nm","n","per","tot","dd","win","h1","h2","btc","eth","lg","sh","negy"]].round(2).to_string(index=False))
print("\nНАЙКРАЩІ по роках:")
for _,x in R.head(10).iterrows(): print(" ",x.nm,"|",x.y)
