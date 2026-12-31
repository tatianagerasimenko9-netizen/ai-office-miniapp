import urllib.request, re, io, zipfile, json, sys
from concurrent.futures import ThreadPoolExecutor
B="https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
def get(u):
    import time
    for k in range(6):
        try: return urllib.request.urlopen(u,timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code==404: return None
            time.sleep(2*(k+1))
        except Exception: time.sleep(2*(k+1))
    print("FAIL",u,flush=True); return None
def ls(prefix, delim=True):
    out=[]; mk=""
    while True:
        x=get(f"{B}?{'delimiter=/&' if delim else ''}prefix={prefix}&marker={mk}")
        if x is None: break
        x=x.decode()
        out+=re.findall(r"<Prefix>([^<]+)</Prefix>",x)[1:] if delim else re.findall(r"<Key>([^<]+\.zip)</Key>",x)
        if "<IsTruncated>true" not in x: break
        mk=re.findall(r"<NextMarker>([^<]+)",x)[0] if delim else re.findall(r"<Key>([^<]+)</Key>",x)[-1]
    return out
syms=[p.split("/")[-2] for p in ls("data/futures/um/monthly/klines/")]
syms=[s for s in syms if s.endswith("USDT")]
print(len(syms),"symbols",flush=True)
def one(s):
    import os
    fp=f'pd/c/{s}.json'
    if os.path.exists(fp): return s,json.load(open(fp))
    keys=ls(f"data/futures/um/monthly/klines/{s}/1d/",False)+ls(f"data/futures/um/daily/klines/{s}/1d/{s}-1d-2026-12",False)
    rows={}
    for k in keys:
        r=get(f"{B}/{k}")
        if not r: continue
        z=zipfile.ZipFile(io.BytesIO(r))
        for ln in z.read(z.namelist()[0]).decode().splitlines():
            p=ln.split(",")
            try: rows[int(p[0])//1000]=(float(p[1]),float(p[2]),float(p[3]),float(p[4]),float(p[7]))
            except: pass
    r=sorted(rows.items()); json.dump(r,open(fp,'w')); return s,r
D={}
with ThreadPoolExecutor(64) as ex:
    for i,(s,r) in enumerate(ex.map(one,syms)):
        if r: D[s]=r
        if i%50==0: print(i,flush=True)
json.dump(D,open("pd/daily.json","w"))
print("done",len(D))
