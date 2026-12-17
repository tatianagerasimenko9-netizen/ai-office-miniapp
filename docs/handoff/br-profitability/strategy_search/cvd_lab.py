"""CVD-дивергенція (ідея з матеріалу власниці, канал Sync&Trade; числа — ГІПОТЕЗА). Записано ДО запуску.
CVD = накопичена сума (купівлі ринком − продажі ринком) з колонки taker_buy klines Binance. Свінг-точки k=3 (підтвердження через 3 бари).
Бичача: два сусідні мінімуми 5–60 барів, ціна нижчий мінімум, CVD вищий → LONG на відкритті бару після підтвердження. Ведмежа — дзеркально → SHORT.
Контроль: ті самі пари мінімумів/максимумів БЕЗ дивергенції CVD. Стоп 2×ATR(14), цілі 2R/3R/6R, утримання 48 барів, комісія 0,10% круг. За трендом / проти тренду (MA200)."""
import io, zipfile, urllib.request, datetime as dt, numpy as np, pandas as pd, sys, pickle, os
from concurrent.futures import ThreadPoolExecutor
U="https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/futures/um/monthly/klines"
OUT=sys.argv[1]
SY="BTC ETH SOL XRP DOGE ADA AVAX LINK DOT LTC BCH NEAR ATOM FIL ETC UNI BNB TRX XLM APT ARB OP SUI INJ".split()
def get(u):
    for k in range(3):
        try: return urllib.request.urlopen(u,timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==404: return None
        except Exception: pass
def job(a):
    s,ym,tf=a; r=get(f"{U}/{s}USDT/{tf}/{s}USDT-{tf}-{ym}.zip"); out=[]
    if r:
        z=zipfile.ZipFile(io.BytesIO(r))
        for ln in z.read(z.namelist()[0]).decode().splitlines():
            p=ln.split(",")
            try: out.append((int(p[0])//1000,float(p[1]),float(p[2]),float(p[3]),float(p[4]),float(p[5]),float(p[9])))
            except: pass
    return (s,tf),out
PK=f"{OUT}/data.pkl"
if os.path.exists(PK): H=pickle.load(open(PK,"rb"))
else:
    J=[];d=dt.date(2022,1,1)
    while d<=dt.date(2026,11,1):
        J+=[(s,f"{d:%Y-%m}","1h") for s in SY]+[(s,f"{d:%Y-%m}","15m") for s in ("BTC","ETH","SOL")]
        d=(d.replace(day=28)+dt.timedelta(days=4)).replace(day=1)
    H={}
    with ThreadPoolExecutor(48) as ex:
        for k,r in ex.map(job,J): H.setdefault(k,[]).extend(r)
    H={k:np.array(sorted(set(v))) for k,v in H.items() if v}; pickle.dump(H,open(PK,"wb"))
print("рядів",len(H),flush=True)
def bars(a,agg):
    df=pd.DataFrame(a,columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t")
    if agg>1:
        df=df.groupby(df.t//(3600*agg)*(3600*agg)).agg(t=("t","first"),o=("o","first"),h=("h","max"),l=("l","min"),c=("c","last"),v=("v","sum"),tb=("tb","sum")).reset_index(drop=True)
    return df
FEE=0.001;K=3;HOLD=48
rows=[]
def run(s,tf,df):
    t,o,h,l,c=(df[x].to_numpy() for x in "tohlc");v=df.v.to_numpy();tb=df.tb.to_numpy();n=len(c)
    cvd=np.cumsum(2*tb-v);pc=np.r_[c[0],c[:-1]];A=pd.Series(np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))).rolling(14).mean().to_numpy();m2=pd.Series(c).rolling(200).mean().to_numpy()
    lowp=[i for i in range(K,n-K) if l[i]==l[i-K:i+K+1].min()];highp=[i for i in range(K,n-K) if h[i]==h[i-K:i+K+1].max()]
    for side,P,price,better in ((1,lowp,l,lambda a,b: cvd[b]>cvd[a]),(-1,highp,h,lambda a,b: cvd[b]<cvd[a])):
        for a,b in zip(P[:-1],P[1:]):
            if not 5<=b-a<=60: continue
            if not ((price[b]<price[a]) if side>0 else (price[b]>price[a])): continue      # нижчий мінімум / вищий максимум ціни
            div=better(a,b);i=b+K
            if i+1>=n-HOLD or not A[i]>0 or np.isnan(m2[i]): continue
            e=o[i+1];rk=2*A[i];trend="за трендом" if side*(c[i]-m2[i])>0 else "проти тренду"
            res={}
            for tp in (2,3,6):
                r=None
                for j in range(i+1,i+1+HOLD):
                    if (l[j]<=e-rk) if side>0 else (h[j]>=e+rk): r=-1.;break
                    if (h[j]>=e+tp*rk) if side>0 else (l[j]<=e-tp*rk): r=float(tp);break
                if r is None: r=side*(c[i+HOLD]-e)/rk
                res[tp]=10*(r-FEE*e/rk)
            rows.append(dict(s=s,tf=tf,side=side,div=div,trend=trend,yr=pd.to_datetime(t[i],unit="s").year,**{f"r{k}":v_ for k,v_ in res.items()}))
for (s,tf0),a in H.items():
    if tf0=="1h":
        run(s,"1h",bars(a,1));run(s,"4h",bars(a,4))
    else: run(s,"15m",bars(a,1))
R=pd.DataFrame(rows);R.to_csv(f"{OUT}/cvd_rows.csv.gz",index=False)
R["per"]=np.where(R.yr<=2024,"22–24","25–26")
print("угод",len(R))
for tf in ("15m","1h","4h"):
    for side,nm in ((1,"LONG (бичача)"),(-1,"SHORT (ведмежа)")):
        for tr in ("за трендом","проти тренду"):
            q=R[(R.tf==tf)&(R.side==side)&(R.trend==tr)]
            for tp in (2,3,6):
                d1=q[q["div"]];d0=q[~q["div"]]
                f=lambda x,p: x[x.per==p][f"r{tp}"].mean()
                print(f"{tf:>3} {nm:15} {tr:12} ціль {tp}R | ДИВЕРГЕНЦІЯ n={len(d1):5} ${d1[f'r{tp}'].mean():+.2f} (22–24 {f(d1,'22–24'):+.2f} | 25–26 {f(d1,'25–26'):+.2f}) | БЕЗ n={len(d0):5} ${d0[f'r{tp}'].mean():+.2f} (22–24 {f(d0,'22–24'):+.2f} | 25–26 {f(d0,'25–26'):+.2f})",flush=True)
