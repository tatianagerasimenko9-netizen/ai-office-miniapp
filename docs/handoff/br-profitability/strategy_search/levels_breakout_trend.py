exec(open("lv_brk.py").read().split("import sys")[0])
a=np.load("lv/BTCUSDT.npy"); t=a[:,0].astype(np.int64)
ud=pd.DataFrame(dict(d=t//86400,c=a[:,4])).groupby("d").c.last()
ma20=ud.rolling(20).mean(); ma50=ud.rolling(50).mean()
rally=((ma20>ma20.shift(5))&(ud<ma50))
down=(ud<ma50)
for hold in (1,5):
    rows=run("BTCUSDT",20,0.5,hold)+run("ETHUSDT",20,0.5,hold)
    d=pd.DataFrame(rows,columns=["sym","sd","st","r","atrp"]); k=d.st//86400-1
    d["rally"]=rally.reindex(k).values; d["down"]=down.reindex(k).values
    for nm,m in (("LONG, BTC rally (як сьогодні)",(d.sd>0)&(d.rally==True)),("LONG, інші дні",(d.sd>0)&(d.rally!=True)),("LONG, BTC під MA50",(d.sd>0)&(d.down==True)),("SHORT, BTC rally",(d.sd<0)&(d.rally==True))):
        g=d[m]; print(f"тримати {hold} дн · {nm}: n={len(g)} ${10*g.r.mean():+.2f}/уг · ${10*g.r.sum():+.0f} · по роках", " ".join(f"{y}:{10*x.r.sum():+.0f}({len(x)})" for y,x in g.groupby(pd.to_datetime(g.st,unit='s').dt.year)))
print("--- фільтр за MA50 BTC ---")
for hold in (1,5):
    rows=run("BTCUSDT",20,0.5,hold)+run("ETHUSDT",20,0.5,hold)
    d=pd.DataFrame(rows,columns=["sym","sd","st","r","atrp"]); k=d.st//86400-1; d["down"]=down.reindex(k).values==True
    for nm,m in (("LONG, BTC над MA50",(d.sd>0)&(~d.down)),("SHORT, BTC під MA50",(d.sd<0)&(d.down)),("SHORT, BTC над MA50",(d.sd<0)&(~d.down)),("РАЗОМ за трендом (LONG над / SHORT під)",((d.sd>0)&(~d.down))|((d.sd<0)&(d.down)))):
        g=d[m].sort_values("st"); p=10*g.r.values; cum=np.cumsum(p)
        print(f"тримати {hold} дн · {nm}: n={len(g)} ${p.mean():+.2f}/уг · ${p.sum():+.0f} · пад ${(cum-np.maximum.accumulate(cum)).min():.0f} · по роках", " ".join(f"{y}:{10*x.r.sum():+.0f}" for y,x in g.groupby(pd.to_datetime(g.st,unit='s').dt.year)))
