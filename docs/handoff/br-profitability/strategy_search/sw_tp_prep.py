"""READ-ONLY. Підготовка для after_tp_lab.py (СВІНГ): угоди з signal_life_lab rows → sig.csv (sym, ts, side, e, sl, tp) і годинні свічки Binance (місячні архіви) у OUT/{SYM}/1h.csv.
Вхід = закриття години перед ts; Stop Loss = вхід × (1 − напрям × rp); Take Profit = вхід + напрям × 6 × ризик (СВІНГ: 3 ATR / 18 ATR). Використання: sw_tp_prep.py ROWS_DIR OUT_DIR SIG.csv"""
import io, os, sys, zipfile, urllib.request, urllib.error, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
RD, OUT, SIG = sys.argv[1], sys.argv[2], sys.argv[3]
X = pd.concat([pd.read_csv(f"{RD}/{f}") for f in sorted(os.listdir(RD)) if ".csv" in f], ignore_index=True)
X = X[X.strat == "СВІНГ"].drop_duplicates(["sym", "ts", "side"])
def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
def kl(j):
    s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"); out = []
    if raw:
        z = zipfile.ZipFile(io.BytesIO(raw))
        for ln in z.read(z.namelist()[0]).decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out
jobs = set()
for s in X.sym.unique():
    d = dt.date(2020, 9, 1)
    while d <= dt.date(2026, 11, 1): jobs.add((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
K = {}
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, sorted(jobs)): K.setdefault(s, []).extend(r)
rows = []
for s, r in K.items():
    if not r: continue
    d = pd.DataFrame(sorted(set(r)), columns=["open_time", "open", "high", "low", "close"]); os.makedirs(f"{OUT}/{s}", exist_ok=True); d.to_csv(f"{OUT}/{s}/1h.csv", index=False)
    t = d.open_time.to_numpy(float); c = d.close.to_numpy(float)
    for q in X[X.sym == s].itertuples(index=False):
        i = int(np.searchsorted(t, q.ts))
        if i < 1 or i >= len(t) or abs(t[i] - q.ts) > 60: continue
        e = c[i - 1]; risk = e * q.rp; sd = int(q.side); rows.append((s, q.ts, sd, e, e - sd * risk, e + sd * 6 * risk))
pd.DataFrame(rows, columns=["sym", "ts", "side", "e", "sl", "tp"]).to_csv(SIG, index=False); print("угод СВІНГ:", len(rows))
