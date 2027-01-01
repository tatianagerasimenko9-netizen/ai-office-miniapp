# ІНТРАДЕЙ: наскільки глибоко ціна йде проти входу (MAE) і чи краща лімітка на відкаті. ГІПОТЕЗА.
import numpy as np, pandas as pd
exec(open("td_re.py").read().split("rows=[]")[0])
rows=[]
for s,G in TDS.groupby("sym"):
    t,h,l,c=C[s]; busy=0
    for q in G.sort_values("ts").itertuples(index=False):
        if q.ts<busy: continue
        i=int(np.searchsorted(t,q.ts))
        if i>=len(t)-2 or abs(t[i]-q.ts)>900: continue
        sd=int(q.side); risk=sd*(q.e-q.sl); rp=risk/q.e
        R,how,jx=walk(h,l,c,i,192,sd,q.e,q.sl,q.tp); busy=t[min(len(t)-1,i+191)]
        seg=slice(i,jx+1)
        mae=((h[seg].max()-q.e) if sd<0 else (q.e-l[seg].min()))/risk   # проти нас до виходу, у R
        rec=dict(sym=s,side=sd,ts=q.ts,rp=rp,how=how,mae=min(mae,1.0),u=10*(R-cost(how,rp)))
        # лімітка на відкаті: вхід на e - sd*z*risk (ближче до стопу), стоп той самий, ціль та сама; чекати до 192 свічок або поки не дійшло до цілі
        for z in (0.25,0.4,0.5,0.6):
            lim=q.e-sd*z*risk; u=np.nan
            for j in range(i,min(len(c),i+192)):
                if (h[j]>=q.tp*1 if False else False): pass
                if (sd<0 and l[j]<=q.tp) or (sd>0 and h[j]>=q.tp): u=0.0; break      # пішло до цілі без відкату — угоди немає
                if (sd<0 and h[j]>=lim) or (sd>0 and l[j]<=lim):
                    r2=abs(lim-q.sl); rp2=r2/lim
                    R2,how2,_=walk(h,l,c,j,192,sd,lim,q.sl,q.tp)
                    # у свічці входу стоп перевіряється walk-ом з j (консервативно)
                    u=10*(R2-cost(how2,rp2)); break
            rec[f"z{z}"]=0.0 if u!=u else u
        rows.append(rec)
TD=pd.DataFrame(rows); TD["y"]=pd.to_datetime(TD.ts,unit="s").dt.year
TD["b24s"]=[TD.side[k]*bch(x,24) for k,x in enumerate(TD.ts)]
TD["hr"]=TD.groupby([TD.ts//3600,TD.side]).sym.transform("size")
TD["btceth"]=TD.groupby([TD.ts//3600,TD.side]).sym.transform(lambda x:int({"BTCUSDT","ETHUSDT"}<=set(x)))
S=TD[(TD.b24s>-2)&(TD.hr<4)&(TD.btceth==0)&(TD.rp>0.003)].copy()
W=S[S.how=="tp"]
print(f"ІНТРАДЕЙ (як надсилається, стоп >0,3%): {len(S)} угод · ${S.u.sum():+,.0f} · до цілі {len(W)}")
print(f"  ВИГРАШНІ угоди: відкат проти входу до цілі — половина ≥{W.mae.median():.2f}R · 1/4 ≥{W.mae.quantile(.75):.2f}R · ≥0,5R (−$5) {100*(W.mae>=.5).mean():.0f}% · ≥0,6R (−$6) {100*(W.mae>=.6).mean():.0f}% · ≥0,8R {100*(W.mae>=.8).mean():.0f}%")
A=S[S.how!="sl"]; print(f"  усі, що НЕ вибило (ціль або час): ≥0,5R {100*(A.mae>=.5).mean():.0f}%")
print(f"  усі угоди: ≥0,5R {100*(S.mae>=.5).mean():.0f}% · ≥0,25R {100*(S.mae>=.25).mean():.0f}%")
print("\n  Лімітка на відкаті (той самий стоп і ціль; якщо ціна пішла до цілі без відкату — угоди немає):")
yr=lambda col: " ".join(f"{y}:{S[S.y==y][col].sum():+.0f}" for y in sorted(S.y.unique()))
print(f"    як зараз (вхід одразу): ${S.u.sum():+,.0f} · ${S.u.mean():+.2f}/уг · {yr('u')}")
for z in (0.25,0.4,0.5,0.6):
    k=f"z{z}"; filled=(S[k]!=0).sum()
    print(f"    лімітка на {z}R ближче до стопу: заповнено {filled} з {len(S)} · ${S[k].sum():+,.0f} · {yr(k)}")
S.to_pickle("td_mae.pkl")
