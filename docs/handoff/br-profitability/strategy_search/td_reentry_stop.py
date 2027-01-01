# ІНТРАДЕЙ: короткий стоп і перезахід після стопу. Як all_lab (walk 192×15хв, комісія FEE+SLP, SENT-фільтр). ГІПОТЕЗА.
import numpy as np, pandas as pd
FEE,SLP=0.001,0.0005
def walk(h,l,c,i0,n,side,e,sl,tp):
    risk=abs(e-sl)
    for j in range(i0,min(len(c),i0+n)):
        if (l[j]<=sl) if side>0 else (h[j]>=sl): return -1.0,"sl",j
        if (h[j]>=tp) if side>0 else (l[j]<=tp): return side*(tp-e)/risk,"tp",j
    j=min(len(c),i0+n)-1; return side*(c[j]-e)/risk,"time",j
cost=lambda how,rp:(FEE+SLP+(SLP if how=="sl" else 0.0))/rp
TDS=pd.read_csv("td_sig.csv"); C={}
for s in TDS.sym.unique():
    d=pd.read_csv(f"c15/{s}/15m.csv").drop_duplicates("open_time").sort_values("open_time")
    C[s]=(d.open_time.to_numpy(float),d.high.to_numpy(float),d.low.to_numpy(float),d.close.to_numpy(float))
bt,_,_,bc=C["BTCUSDT"]
def bch(ts,hrs):
    i=int(np.searchsorted(bt,ts,side="right"))-1; k=hrs*4
    return np.nan if i<k else 100*(bc[i]/bc[i-k]-1)
rows=[]
for s,G in TDS.groupby("sym"):
    t,h,l,c=C[s]; busy=0
    for q in G.sort_values("ts").itertuples(index=False):
        if q.ts<busy: continue
        i=int(np.searchsorted(t,q.ts))
        if i>=len(t)-2 or abs(t[i]-q.ts)>900: continue
        sd=int(q.side); risk=sd*(q.e-q.sl); rp=risk/q.e
        R,how,jx=walk(h,l,c,i,192,sd,q.e,q.sl,q.tp); busy=t[min(len(t)-1,i+191)]
        rec=dict(sym=s,side=sd,ts=q.ts,rp=rp,u=10*(R-cost(how,rp)),how=how)
        # перезахід після стопу: 15-хв закриття назад за ціною входу протягом K свічок після стопу
        if how=="sl":
            for K in (16,96):
                for buf in (0.0,0.5):
                    key=f"re{K}_{buf}"; rec[key]=np.nan
                    for j in range(jx+1,min(len(c)-2,jx+1+K)):
                        if (c[j]<q.e) if sd<0 else (c[j]>q.e):
                            ext=h[jx:j+1].max() if sd<0 else l[jx:j+1].min()
                            e2=c[j]; sl2=ext+sd*(-1)*buf*risk if True else ext
                            sl2=ext+(buf*risk if sd<0 else -buf*risk)
                            r2=sd*(e2-sl2)
                            if r2<=0: break
                            rp2=abs(e2-sl2)/e2
                            if (q.tp-e2)*sd<=0: break
                            R2,how2,_=walk(h,l,c,j+1,192,sd,e2,sl2,q.tp)
                            rec[key]=10*(R2-cost(how2,rp2)); break
        rows.append(rec)
TD=pd.DataFrame(rows); TD["y"]=pd.to_datetime(TD.ts,unit="s").dt.year
TD["b24s"]=[TD.side[k]*bch(x,24) for k,x in enumerate(TD.ts)]
TD["hr"]=TD.groupby([TD.ts//3600,TD.side]).sym.transform("size")
TD["btceth"]=TD.groupby([TD.ts//3600,TD.side]).sym.transform(lambda x:int({"BTCUSDT","ETHUSDT"}<=set(x)))
S=TD[(TD.b24s>-2)&(TD.hr<4)&(TD.btceth==0)].copy()
yr=lambda g: " ".join(f"{y}:{g[g.y==y].u.sum():+.0f}({(g.y==y).sum()})" for y in sorted(g.y.unique()))
print(f"ІНТРАДЕЙ (надсилаються за фільтрами): {len(S)} угод · ${S.u.mean():+.2f}/уг · ${S.u.sum():+,.0f} · по роках {yr(S)}")
print("\n=== за відстанню стопу ===")
S["b"]=pd.cut(100*S.rp,[0,0.3,0.45,0.6,0.8,1.0,1.5,3.1])
for b,g in S.groupby("b",observed=True):
    print(f"  стоп {b}%: {len(g)} угод · ${g.u.mean():+.2f}/уг · до цілі {100*(g.how=='tp').mean():.0f}% · ${g.u.sum():+.0f} · {yr(g)}")
for th in (0.45,0.6,0.8):
    m=S.rp*100<th; a=S[~m]; b_=S.copy(); b_.loc[m,"u"]=b_.loc[m,"u"]/2
    print(f"  стоп <{th}%: не брати → {len(a)} угод ${a.u.sum():+,.0f} ({yr(a)}) · по $5 → ${b_.u.sum():+,.0f}")
print("\n=== перезахід після стопу (той самий бік; 15-хв закриття назад за входом; стоп за крайньою точкою після стопу + буфер; ціль та сама) ===")
for K in (16,96):
    for buf in (0.0,0.5):
        k=f"re{K}_{buf}"; g=S[S[k].notna()]
        print(f"  протягом {K//4} год, буфер {buf}R: перезаходів {len(g)} · ${g[k].mean():+.2f}/уг · ${g[k].sum():+,.0f} · плюс {100*(g[k]>0).mean():.0f}% · по роках " + " ".join(f"{y}:{g[g.y==y][k].sum():+.0f}({(g.y==y).sum()})" for y in sorted(g.y.unique())))
print("\n=== останні 20 SHORT угод у базі (для звірки з наживо) ===")
print(S[S.side<0].tail(8)[["sym","ts","rp","how","u"]].assign(ts=lambda x: pd.to_datetime(x.ts,unit="s")).to_string(index=False))
