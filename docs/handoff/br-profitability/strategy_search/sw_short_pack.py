# Пачка відкритих SHORT СВІНГу і ріст BTC: що буває і чи допомагає $5 / не брати / закрити. swmfe_trades.csv (усі сигнали СВІНГу 2022–26). ГІПОТЕЗА.
import numpy as np, pandas as pd
D=pd.read_csv("/home/user/ai-office-miniapp/docs/handoff/br-profitability/swmfe_trades.csv")
D["ex"]=D.ts+D.hold*14400; D["d0"]=(D.ts//86400).astype(int); D["dx"]=(D.ex//86400).astype(int)
b=np.load("lv/BTCUSDT.npy"); bd=pd.DataFrame(dict(d=b[:,0].astype(np.int64)//86400,c=b[:,4])).groupby("d").c.last()
days=np.arange(D.d0.min(),D.dx.max()+1)
S=D[D.side<0]; L=D[D.side>0]
openS=pd.Series(0,index=days); 
for a,z in zip(S.d0,S.dx): openS.loc[a:z-1]+=1
print(f"угод {len(D)} (SHORT {len(S)}, LONG {len(L)}); відкритих SHORT одночасно: медіана {openS.median():.0f}, 80% {openS.quantile(.8):.0f}, 90% {openS.quantile(.9):.0f}, 95% {openS.quantile(.95):.0f}, макс {openS.max()}")
D["openS_at_entry"]=openS.reindex(D.d0).values
def dd(p): c=np.cumsum(p); return (c-np.maximum.accumulate(c)).min()
def acct(nm,u):
    o=np.argsort(D.ts.values); p=u[o]; yrs=pd.Series(u,index=D.y).groupby(level=0).sum()
    print(f"  {nm:55s} ${p.sum():+,.0f} · падіння ${dd(p):,.0f} · "+" ".join(f"{y}:{v:+.0f}" for y,v in yrs.items()))
# 1) що буває з пачкою, коли BTC росте
print("\n=== дні з великою пачкою SHORT: результат відкритих шортів залежно від BTC за наступні 5 днів ===")
for q in (0.8,0.9):
    th=openS.quantile(q); pk=openS[openS>=th].index
    fw=(bd.shift(-5)/bd-1).reindex(pk)
    for nm,m in (("BTC +5% і більше",fw>=0.05),("BTC +2…5%",(fw>=0.02)&(fw<0.05)),("BTC −2…+2%",fw.abs()<0.02),("BTC −2% і нижче",fw<=-0.02)):
        ds=pk[m.values]; 
        if not len(ds): continue
        # шорти, відкриті в ці дні: середній результат у $
        res=[S[(S.d0<=d)&(S.dx>d)].usd.sum() for d in ds]; n=[((S.d0<=d)&(S.dx>d)).sum() for d in ds]
        print(f"  пачка ≥{th:.0f} (топ {int(100-q*100)}%), {nm}: днів {len(ds)} ({100*len(ds)/len(pk):.0f}%) · відкритих у середньому {np.mean(n):.0f} · їхній підсумок у середньому ${np.mean(res):+.0f} (${np.mean(res)/np.mean(n):+.2f} на угоду)")
# 2) нові SHORT при великій пачці
print("\n=== нові SHORT, коли вже відкрито багато SHORT ===")
for q in (0.5,0.8,0.9,0.95):
    th=openS.quantile(q); m=(D.side<0)&(D.openS_at_entry>=th); g=D[m]
    print(f"  відкрито ≥{th:.0f}: нових SHORT {len(g)} · ${g.usd.mean():+.2f}/уг · інші SHORT ${D[(D.side<0)&~m].usd.mean():+.2f} · по роках "+" ".join(f"{y}:{x.usd.mean():+.2f}({len(x)})" for y,x in g.groupby("y")))
print("\n=== рахунок (усі сигнали СВІНГу, $10) ===")
u0=D.usd.values.copy(); acct("як зараз",u0)
for q in (0.8,0.9,0.95):
    th=openS.quantile(q); m=((D.side<0)&(D.openS_at_entry>=th)).values
    u=u0.copy(); u[m]/=2; acct(f"нові SHORT при ≥{th:.0f} відкритих → $5",u)
    u=u0.copy(); u[m]=0; acct(f"нові SHORT при ≥{th:.0f} відкритих → не брати",u)
# 3) закрити всі шорти, коли пачка велика і BTC за 3 дні +X% (за денними знімками d1..d10 у R)
print("\n=== закрити всі відкриті SHORT, коли пачка велика і BTC різко росте (вихід за денним знімком) ===")
snap=D[[f"d{k}" for k in range(1,11)]].values
b3=(bd/bd.shift(3)-1)
for q in (0.8,0.9):
    th=openS.quantile(q)
    for x in (0.03,0.05,0.08):
        trig=set(d for d in openS.index if openS[d]>=th and b3.get(d,0)>=x)
        u=u0.copy(); closed=0
        for i,(sd,d0,dx) in enumerate(zip(D.side.values,D.d0.values,D.dx.values)):
            if sd>0: continue
            for d in range(d0+1,min(dx,d0+11)):
                if d in trig:
                    k=d-d0; v=snap[i,k-1]
                    if v==v: u[i]=10*v-1.5; closed+=1
                    break
        acct(f"пачка ≥{th:.0f}, BTC за 3 дні ≥+{int(x*100)}% → закрити ({closed} угод)",u)
