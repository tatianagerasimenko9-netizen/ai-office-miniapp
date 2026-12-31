# Злет у кілька разів → падіння від піку → що далі (ГІПОТЕЗА; пороги — варіанти, не з першоджерела)
import json, numpy as np, pandas as pd, sys
D=json.load(open(sys.argv[1])); FEE=0.0015
W=60   # вікно піку і злету, днів
def events(rows, R, DD):
    t=np.array([r[0] for r in rows]); o,h,l,c,q=(np.array([r[1][i] for r in rows]) for i in range(5))
    ev=[]; used=set(); n=len(t); last=-10**9
    for j in range(2*W,n-1):
        k=j-W+int(np.argmax(h[j-W:j+1]))         # пік за останні 60 днів
        if k in used or k==j: continue
        L=l[max(0,k-W):k+1].min()                  # мінімум за 60 днів до піку
        P=h[k]
        if P/L<R or c[j]>P*(1-DD): continue
        if h[k+1:j+1].max()>=P: continue
        used.add(k)
        if j-last<60: continue
        last=j
        e=c[j]; f={}
        for d in (7,14,30,60):
            f[d]=c[j+d]/e-1 if j+d<n else np.nan
        hh=h[j+1:j+31]; ll=l[j+1:j+31]
        first=None
        for a,b in zip(hh,ll):
            up=a>=e*1.3; dn=b<=e*0.7
            if up and dn: first="обидва"; break
            if up: first="+30"; break
            if dn: first="-30"; break
        ev.append(dict(t=t[j],R=P/L,P=P,L=L,e=e,ofl=e/L,days=j-k,f7=f[7],f14=f[14],f30=f[30],f60=f[60],
                       mx=hh.max()/e-1 if len(hh) else np.nan, mn=ll.min()/e-1 if len(ll) else np.nan, first=first,
                       below_low=(l[j+1:j+61]<L).any() if j+1<n else False))
    return ev
def rep(R,DD):
    rows=[]
    for s,r in D.items():
        if len(r)<2*W+10: continue
        for e in events(r,R,DD): e["sym"]=s; rows.append(e)
    d=pd.DataFrame(rows)
    print(f"\n=== злет ≥{R}× за ≤60 днів, потім закриття ≥{int(DD*100)}% нижче піку ===")
    if d.empty: print("  подій немає"); return d
    d["yr"]=pd.to_datetime(d.t,unit="s").dt.year
    print(f"  подій {len(d)} (монет {d.sym.nunique()}); медіана злету {d.R.median():.1f}×; днів від піку до сигналу — медіана {d.days.median():.0f}")
    for k in ("f7","f14","f30","f60"):
        x=d[k].dropna(); print(f"  через {k[1:]} дн: медіана {x.median()*100:+.0f}% · вище входу {100*(x>0).mean():.0f}% · середнє {x.mean()*100:+.0f}% (n={len(x)})")
    print(f"  за 30 днів: найвищий відскок — медіана {d.mx.median()*100:+.0f}%; найглибше падіння — медіана {d.mn.median()*100:+.0f}%")
    fc=d['first'].value_counts(dropna=False); print("  що першим за 30 днів (±30%):", dict(fc))
    print(f"  ціна впала нижче старту злету за 60 днів: {100*d.below_low.mean():.0f}%")
    # угода по $10 ризику, стоп і ціль 30% (ГІПОТЕЗА); якщо обидва — рахуємо стоп
    for sd,nm in ((1,"LONG"),(-1,"SHORT")):
        win = d['first']==("+30" if sd==1 else "-30"); los = d['first'].isin(["обидва","-30" if sd==1 else "+30"])
        tm = d['first'].isna()
        pnl = np.where(win,10,np.where(los,-10, 10*sd*d.f30.fillna(0)/0.3)) - 10*FEE/0.3
        d["p_"+nm]=pnl
        print(f"  {nm} по $10 (стоп/ціль 30%): угод {len(d)} · ${pnl.sum():+,.0f} · ${pnl.mean():+.2f}/угоду · ціль {win.sum()} / стоп {los.sum()} / за часом {tm.sum()}")
    print("  по роках:", " ".join(f"{y}: {g.shape[0]} под., 30дн мед {g.f30.median()*100:+.0f}%, LONG ${g.p_LONG.sum():+.0f}, SHORT ${g.p_SHORT.sum():+.0f}" for y,g in d.groupby("yr")))
    return d
for R in (3,5,10):
    for DD in (0.5,0.6,0.7):
        d=rep(R,DD)
        if R==5 and DD==0.6 and not d.empty:
            print("  приклади:"); 
            for _,x in d.sort_values("t").tail(15).iterrows():
                print(f"    {x.sym:14s} {pd.to_datetime(x.t,unit='s').date()} злет {x.R:.0f}× · через 30дн {x.f30*100:+.0f}% · перше: {x['first']}")

# LONG з коротким стопом: стоп під мінімумом останніх 3 днів (−1%) — як у FIGHT під 0.0156 (ГІПОТЕЗА)
def tight(R,DD):
    out=[]
    for s,rows in D.items():
        if len(rows)<2*W+10: continue
        t=np.array([r[0] for r in rows]); h=np.array([r[1][1] for r in rows]); l=np.array([r[1][2] for r in rows]); c=np.array([r[1][3] for r in rows])
        for e in events(rows,R,DD):
            j=int(np.searchsorted(t,e["t"])); en=c[j]; sl=l[max(0,j-2):j+1].min()*0.99; risk=en-sl
            if risk<=0: continue
            mx=en; hit=None
            for i in range(j+1,min(j+61,len(t))):
                if l[i]<=sl: hit=i; break
                mx=max(mx,h[i])
            out.append(dict(sym=s,t=e["t"],stop_pct=risk/en,stopped=hit is not None,days=(hit-j) if hit else None,
                            up=mx/en-1, Rmax=(mx-en)/risk, P=e["P"], back=(mx-en)/(e["P"]-en)))
    d=pd.DataFrame(out)
    print(f"\n=== LONG з коротким стопом (під мінімум 3 днів −1%), злет ≥{R}×, падіння ≥{int(DD*100)}% ===")
    if d.empty: print("  подій немає"); return
    print(f"  угод {len(d)} · стоп у середньому {d.stop_pct.median()*100:.0f}% від входу · вибило за 60 днів {100*d.stopped.mean():.0f}% (медіана через {d.days.median():.0f} дн)")
    q=d.up.quantile([.25,.5,.75,.9]); print(f"  найвище, куди дійшло ДО стопу (60 дн): чверть угод ≤{q[.25]*100:+.0f}% · половина ≤{q[.5]*100:+.0f}% · 3/4 ≤{q[.75]*100:+.0f}% · 10% угод ≥{q[.9]*100:+.0f}%")
    print(f"  у ризиках: медіана {d.Rmax.median():.1f}R · дійшли до 1R {100*(d.Rmax>=1).mean():.0f}% · 2R {100*(d.Rmax>=2).mean():.0f}% · 3R {100*(d.Rmax>=3).mean():.0f}% · 5R {100*(d.Rmax>=5).mean():.0f}%")
    print(f"  відкат від падіння (частка шляху назад до піку): медіана {d.back.median()*100:.0f}% · ≥25% шляху {100*(d.back>=.25).mean():.0f}% · ≥50% {100*(d.back>=.5).mean():.0f}%")
    for tr in (1,2,3):
        p=np.where(d.Rmax>=tr, 10*tr, -10) - 10*FEE/d.stop_pct
        print(f"  ціль {tr}R по $10: ${p.sum():+,.0f} · ${p.mean():+.2f}/угоду")
for R in (3,5):
    for DD in (0.5,0.6): tight(R,DD)
