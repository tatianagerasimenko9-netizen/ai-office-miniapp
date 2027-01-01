# ІНТРАДЕЙ: супровід після входу — стоп у вхід після +X R, часовий вихід, частковий тейк. Ті самі сигнали, стоп і ціль. ГІПОТЕЗА.
import numpy as np, pandas as pd
exec(open("td_re.py").read().split("rows=[]")[0])
def sim(h,l,c,i0,n,sd,e,sl,tp,be=None,tstop=None,tmove=None,part=None):
    risk=abs(e-sl); cur=sl; half=1.0; got=0.0
    for j in range(i0,min(len(c),i0+n)):
        if (l[j]<=cur) if sd>0 else (h[j]>=cur): return got+half*sd*(cur-e)/risk,"sl" if cur==sl else "be"
        if (h[j]>=tp) if sd>0 else (l[j]<=tp): return got+half*sd*(tp-e)/risk,"tp"
        fav=sd*((h[j] if sd>0 else l[j])-e)/risk
        if part and half==1.0 and fav>=part: got=0.5*part; half=0.5; cur=e
        if be and fav>=be: cur=e if sd*(cur-e)<0 else cur
        if tstop and j-i0+1>=tstop and sd*(c[j]-e)/risk<(tmove or 0): return got+half*sd*(c[j]-e)/risk,"time"
    j=min(len(c),i0+n)-1; return got+half*sd*(c[j]-e)/risk,"time"
V={"як зараз":{},"стоп у вхід після +1R":dict(be=1.0),"після +1,5R":dict(be=1.5),"після +2R":dict(be=2.0),
   "½ на +1R і стоп у вхід":dict(part=1.0),"½ на +1,5R і стоп у вхід":dict(part=1.5),"½ на +2R":dict(part=2.0),
   "вийти, якщо за 4 год не в плюсі":dict(tstop=16,tmove=0.0),"за 8 год не в плюсі":dict(tstop=32,tmove=0.0),"за 12 год < +0,5R":dict(tstop=48,tmove=0.5)}
rows=[]
for s,G in TDS.groupby("sym"):
    t,h,l,c=C[s]; busy=0
    for q in G.sort_values("ts").itertuples(index=False):
        if q.ts<busy: continue
        i=int(np.searchsorted(t,q.ts))
        if i>=len(t)-2 or abs(t[i]-q.ts)>900: continue
        sd=int(q.side); rp=abs(q.e-q.sl)/q.e; busy=t[min(len(t)-1,i+191)]
        r=dict(sym=s,side=sd,ts=q.ts,rp=rp)
        for nm,kw in V.items():
            R,how=sim(h,l,c,i,192,sd,q.e,q.sl,q.tp,**kw); r[nm]=10*(R-cost(how,rp)); r[nm+"_sl"]=how=="sl"
        rows.append(r)
T=pd.DataFrame(rows); T["y"]=pd.to_datetime(T.ts,unit="s").dt.year
T["b24s"]=[T.side[k]*bch(x,24) for k,x in enumerate(T.ts)]; T["hr"]=T.groupby([T.ts//3600,T.side]).sym.transform("size")
T["btceth"]=T.groupby([T.ts//3600,T.side]).sym.transform(lambda x:int({"BTCUSDT","ETHUSDT"}<=set(x)))
S=T[(T.b24s>-2)&(T.hr<4)&(T.btceth==0)&(T.rp>0.003)].sort_values("ts")
for nm in V:
    p=S[nm].values; cum=np.cumsum(p)
    print(f"{nm:32s} ${p.sum():+7,.0f} пад ${(cum-np.maximum.accumulate(cum)).min():7,.0f} повних стопів {S[nm+'_sl'].mean():.0%} | "+" ".join(f"{y}:{S[S.y==y][nm].sum():+.0f}" for y in sorted(S.y.unique())))
T.to_pickle("td_manage.pkl")
