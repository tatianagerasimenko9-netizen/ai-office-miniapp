# ІНТРАДЕЙ: чим виграшні угоди відрізняються від стопів. Ознаки на момент входу (лише минулі свічки): рівні, фігури свічок, об'єм, тренд, RSI, BTC.
# Перевірка: кожна ознака по п'ятинах — однаково в 2024, 2025, 2026; модель навчена на минулому, перевірка на наступному році. ГІПОТЕЗА.
import numpy as np, pandas as pd
T=pd.read_pickle("td_stop.pkl"); T=T[(T.b24s>-2)&(T.hr<4)&(T.btceth==0)&(T.rp>0.003)].copy().reset_index(drop=True); T["u"]=T["S0 як зараз"]; T["win"]=(T["S0 як зараз_w"]).astype(int)
C={}
for s in T.sym.unique():
    d=pd.read_csv(f"c15/{s}/15m.csv").drop_duplicates("open_time").sort_values("open_time"); C[s]=d
bt=C["BTCUSDT"]; BT=bt.open_time.to_numpy(float); BC=bt.close.to_numpy(float)
def rsi(x,n=14):
    d=np.diff(x); up=pd.Series(np.maximum(d,0)).ewm(alpha=1/n,adjust=False).mean().iloc[-1]; dn=pd.Series(np.maximum(-d,0)).ewm(alpha=1/n,adjust=False).mean().iloc[-1]
    return 100-100/(1+up/dn) if dn>0 else 100
F=[]
for q in T.itertuples():
    d=C[q.sym]; t=d.open_time.to_numpy(float); o,h,l,c,v=(d[k].to_numpy(float) for k in ("open","high","low","close","volume"))
    i=int(np.searchsorted(t,q.ts)); sd=q.side; e=c[i-1] if i>0 else np.nan
    if i<96*21: F.append({}); continue
    # денні рівні (доба UTC)
    day0=(t[i]//86400)*86400; j0=int(np.searchsorted(t,day0))
    jy=int(np.searchsorted(t,day0-86400)); yh,yl=h[jy:j0].max(),l[jy:j0].min()
    j20=int(np.searchsorted(t,day0-20*86400)); h20,l20=h[j20:j0].max(),l[j20:j0].min()
    dh=[h[int(np.searchsorted(t,day0-k*86400)):int(np.searchsorted(t,day0-(k-1)*86400))].max()-l[int(np.searchsorted(t,day0-k*86400)):int(np.searchsorted(t,day0-(k-1)*86400))].min() for k in range(1,15)]
    A=np.mean(dh); E=q.ts and e
    ahead_lv=[x for x in (yh,yl,h20,l20) if (x-e)*sd>0]; behind_lv=[x for x in (yh,yl,h20,l20) if (x-e)*sd<0]
    dn_ahead=min([abs(x-e) for x in ahead_lv])/A if ahead_lv else 3.0
    dn_behind=min([abs(x-e) for x in behind_lv])/A if behind_lv else 3.0
    dayh,dayl=(h[j0:i].max(),l[j0:i].min()) if i>j0 else (e,e)
    pos_day=((e-dayl)/(dayh-dayl) if dayh>dayl else .5); pos_day=pos_day if sd>0 else 1-pos_day
    rng=h[i-1]-l[i-1]; body=c[i-1]-o[i-1]; a15=np.mean(h[i-97:i-1]-l[i-97:i-1])
    wick_against=((l[i-1:i].min() if sd>0 else 0)); 
    wa=(min(o[i-1],c[i-1])-l[i-1]) if sd>0 else (h[i-1]-max(o[i-1],c[i-1]))   # хвіст на користь (відкинуто ціною)
    engulf=int(sd*body>0 and abs(body)>abs(c[i-2]-o[i-2]) and sd*(c[i-2]-o[i-2])<0)
    inside=int(h[i-2]<=h[i-3] and l[i-2]>=l[i-3])
    run=0
    for k in range(i-1,i-13,-1):
        if sd*(c[k]-o[k])>0: run+=1
        else: break
    cnt_against=sum(1 for k in range(i-8,i) if sd*(c[k]-o[k])<0)
    ema=lambda x,n: pd.Series(x).ewm(span=n,adjust=False).mean().iloc[-1]
    c1h=c[i-4*60:i][3::4]; c4h=c[i-16*60:i][15::16]
    bi=int(np.searchsorted(BT,q.ts))-1
    rn=10**np.floor(np.log10(e)); rnd=min(abs(e-np.round(e/rn*2)/2*rn), abs(e-np.round(e/rn*10)/10*rn))/A
    F.append(dict(
        lv_ahead=dn_ahead, lv_behind=dn_behind, pos_day=pos_day, beyond_y=sd*(e-(yh if sd>0 else yl))/A, beyond_20=sd*(e-(h20 if sd>0 else l20))/A,
        round_dist=rnd, stop_atr=abs(q.rp*e)/A, day_used=(dayh-dayl)/A,
        bar_size=rng/a15, body_dir=sd*body/(rng+1e-12), wick_for=wa/(rng+1e-12), engulf=engulf, inside_before=inside, run=run, cnt_against8=cnt_against,
        vol_x=v[i-1]/np.mean(v[i-97:i-1]), vol4_x=v[i-4:i].sum()/np.mean(v[i-97:i-1])/4,
        rsi15=rsi(c[i-60:i]) if sd>0 else 100-rsi(c[i-60:i]), rsi1h=rsi(c1h) if sd>0 else 100-rsi(c1h),
        tr1h=sd*(c1h[-1]/ema(c1h,20)-1), tr4h=sd*(c4h[-1]/ema(c4h,20)-1), tr4h50=sd*(c4h[-1]/ema(c4h,50)-1),
        comp=np.mean(h[i-16:i]-l[i-16:i])/a15, mom4=sd*(c[i-1]/c[i-17]-1)/ (A/e), mom24=sd*(c[i-1]/c[i-97]-1)/(A/e),
        btc4=sd*(BC[bi]/BC[bi-16]-1)*100, btc24=sd*(BC[bi]/BC[bi-96]-1)*100, rel24=sd*((c[i-1]/c[i-97])/(BC[bi]/BC[bi-96])-1)*100,
        hour=pd.Timestamp(q.ts,unit="s",tz="Europe/Kyiv").hour))
X=pd.DataFrame(F); D=pd.concat([T[["sym","side","ts","y","u","win"]],X],axis=1).dropna()
D.to_pickle("td_feat.pkl"); print("угод",len(D),"виграшних",D.win.mean().round(3))
rows=[]
for f in X.columns:
    if f=="hour": continue
    try: qq=pd.qcut(D[f].rank(method="first"),5,labels=False)
    except Exception: continue
    for k in range(5):
        g=D[qq==k]; yy=g.groupby("y").u.mean()
        rows.append((f,k+1,round(g[f].min(),3),round(g[f].max(),3),len(g),round(g.u.mean(),2),round(g.win.mean(),3),yy.round(2).to_dict()))
R=pd.DataFrame(rows,columns=["ознака","п'ятина","від","до","n","$/уг","до цілі","по роках"])
ok=R[[all(v<0 for v in d.values()) and len(d)==3 for d in R["по роках"]]]
print("\nП'ЯТИНИ В МІНУСІ В КОЖНОМУ РОЦІ 2024/2025/2026:"); print(ok.to_string(index=False))
ok2=R[[all(v>3.0 for v in d.values()) and len(d)==3 for d in R["по роках"]]]
print("\nП'ЯТИНИ > +$3 В КОЖНОМУ РОЦІ:"); print(ok2.to_string(index=False))
