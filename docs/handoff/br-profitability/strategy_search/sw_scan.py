# Пошук умов, за яких СВІНГ частіше вибиває: перебір ознак (години, дні, число місяця, тренди, індикатори). Межі груп — з 2022–24, перевірка — 2025–26. ГІПОТЕЗА.
import numpy as np, pandas as pd
D=pd.read_csv("/home/user/ai-office-miniapp/docs/handoff/br-profitability/swmfe_trades.csv")
dtk=pd.to_datetime(D.ts,unit="s",utc=True).dt.tz_convert("Europe/Kyiv")
D["dom"]=dtk.dt.day; D["month"]=dtk.dt.month; D["wom"]=(dtk.dt.day-1)//7+1; D["eom"]=(dtk.dt.days_in_month-dtk.dt.day)<=2
D["hourK"]=dtk.dt.hour; D["dowK"]=dtk.dt.dayofweek
D["sl"]=(D.why=="SL").astype(int)
TR=D[D.y<=2024]; TE=D[D.y>=2025]
num=["ret6","ret18","ret42","ret180","atr_pct","dist200","rsi","volx","rpos","btc7","btcd","risk_pct"]
cat=["hourK","dowK","dom","wom","month","eom","sig"]
out=[]
def rec(feat,lab,mtr,mte):
    a,b=TR[mtr],TE[mte]
    if len(a)<150 or len(b)<80: return
    yrs=D[pd.concat([mtr,mte]).reindex(D.index).fillna(False).astype(bool)].groupby("y").usd.mean()
    out.append(dict(feat=feat,grp=lab,n1=len(a),n2=len(b),u1=a.usd.mean(),u2=b.usd.mean(),sl1=a.sl.mean(),sl2=b.sl.mean(),
        rest1=TR[~mtr].usd.mean(),rest2=TE[~mte].usd.mean(),neg_years=int((yrs<0).sum()),years=len(yrs)))
for side in (-1,1):
    pass
for f in num:
    for sd in (-1,1):
        tr=TR[TR.side==sd]; q=tr[f].quantile([.2,.4,.6,.8]).values
        bins=[-np.inf,*q,np.inf]
        for k in range(5):
            lo,hi=bins[k],bins[k+1]
            mtr=(TR.side==sd)&(TR[f]>lo)&(TR[f]<=hi); mte=(TE.side==sd)&(TE[f]>lo)&(TE[f]<=hi)
            rec(f"{f} {'S' if sd<0 else 'L'}",f"Q{k+1} ({lo:.3g}…{hi:.3g}]",mtr,mte)
for f in cat:
    for sd in (-1,1):
        for v in sorted(D[f].unique()):
            rec(f"{f} {'S' if sd<0 else 'L'}",str(v),(TR.side==sd)&(TR[f]==v),(TE.side==sd)&(TE[f]==v))
R=pd.DataFrame(out)
print("База: 2022–24",len(TR),f"${TR.usd.mean():+.2f}, стоп {TR.sl.mean():.0%}; 2025–26",len(TE),f"${TE.usd.mean():+.2f}, стоп {TE.sl.mean():.0%}")
bad=R[(R.u1<0)&(R.u2<0)&(R.neg_years>=R.years-1)].sort_values("u2")
print("\nГРУПИ В МІНУСІ В ОБОХ ПЕРІОДАХ (кандидати «не брати»):")
print(bad.to_string(index=False,float_format=lambda x:f"{x:.2f}"))
good=R[(R.u1>R.rest1+3)&(R.u2>R.rest2+3)&(R.neg_years==0)].sort_values("u2",ascending=False)
print("\nГРУПИ ЗНАЧНО КРАЩІ В ОБОХ ПЕРІОДАХ:")
print(good.head(25).to_string(index=False,float_format=lambda x:f"{x:.2f}"))
R.to_csv("sw_scan.csv",index=False)
