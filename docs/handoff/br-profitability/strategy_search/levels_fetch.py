import urllib.request, io, zipfile, time, datetime as dt, numpy as np
from concurrent.futures import ThreadPoolExecutor
B="https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/futures/um"
def get(u):
    for k in range(6):
        try: return urllib.request.urlopen(u,timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==404: return None
            time.sleep(2*(k+1))
        except Exception: time.sleep(2*(k+1))
def one(j):
    s,per,tag=j; r=get(f"{B}/{per}/klines/{s}/5m/{s}-5m-{tag}.zip"); out=[]
    if r:
        z=zipfile.ZipFile(io.BytesIO(r))
        for ln in z.read(z.namelist()[0]).decode().splitlines():
            p=ln.split(",")
            try: out.append((int(p[0])//1000,float(p[1]),float(p[2]),float(p[3]),float(p[4])))
            except: pass
    return s,out
jobs=[]
for s in ("BTCUSDT","ETHUSDT"):
    d=dt.date(2020,1,1)
    while d<=dt.date(2026,11,1): jobs.append((s,"monthly",d.strftime("%Y-%m"))); d=(d.replace(day=28)+dt.timedelta(days=4)).replace(day=1)
    for i in range(1,32): jobs.append((s,"daily",f"2026-12-{i:02d}"))
R={}
with ThreadPoolExecutor(32) as ex:
    for s,o in ex.map(one,jobs): R.setdefault(s,[]).extend(o)
for s,v in R.items():
    a=np.array(sorted(set(v))); np.save(f"lv/{s}.npy",a); print(s,len(a),a[0,0],a[-1,0])
