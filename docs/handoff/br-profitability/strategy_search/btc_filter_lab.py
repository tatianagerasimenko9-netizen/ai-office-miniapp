"""READ-ONLY. ФІЛЬТР БІТКОЇНА для B&R і для ВІДСКОКУ (29.11.2026, рішення власниці: «вмикати B&R чи ні — після перевірки фільтра біткоїна»). Записано ДО запуску. ГІПОТЕЗА.
Дані — готові журнали угод: data/br_hist_trades.csv.gz (B&R «як є» на M15, 12 монет, 2022–2026; стоп сигналу, ціль 2R: стовпчик o1_2; ціль 1R і 3R — довідково)
і data/bounce_trades.csv.gz (відскок після зливу, 2020–2026; ціль 2R: r2). BTC — годинні закриття Binance USDT-M.
ОЗНАКА (та сама, що на картках ІНТРАДЕЮ/СВІНГу): BTC за 24 год до сигналу в бік угоди: «за нас» (> 0) · «проти 0–2%» · «проти > 2%»; довідково «за нас > 2%».
Ризик $10, комісія 0,10% (B&R; у дужках 0,04%). «ПРАЦЮЄ» = група в плюсі в КОЖНОМУ році (періоді) при n ≥ 200; «ФІЛЬТР КОРИСНИЙ» = група «проти > 2%» гірша за решту в кожному році.
Використання: btc_filter_lab.py DATA_DIR"""
import io, sys, zipfile, urllib.request, urllib.error, time
import numpy as np, pandas as pd
D = sys.argv[1]
def get(ym):
    url = f"https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{ym}.zip"
    for a in range(5):
        try: raw = urllib.request.urlopen(url, timeout=120).read(); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3)
        except Exception: time.sleep(3)
    else: return None
    with zipfile.ZipFile(io.BytesIO(raw)) as z: x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None, usecols=[0, 4], names=["t", "c"], dtype=str)
    x = x[x.t.str.isdigit()].astype(float); x["t"] = np.where(x.t > 1e11, x.t // 1000, x.t); return x
B = pd.concat([p for p in (get(f"{y}-{m:02d}") for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)) if p is not None]).drop_duplicates("t").sort_values("t"); bt = B.t.to_numpy(); bc = B.c.to_numpy()
def b24(ts, side):
    i = np.searchsorted(bt, ts - 3600, side="right") - 1; ok = (i >= 24) & (ts - bt[np.maximum(i, 0)] < 3 * 3600); i = np.maximum(i, 24)
    return np.where(ok, side * 100 * (bc[i] / bc[i - 24] - 1), np.nan)
def table(X, col, grp, title, fee2=None):
    print(f"\n{title}: угод {len(X)}"); keys = sorted(X[grp].unique())
    def ln(nm, x):
        if len(x) < 30: print(f"  {nm:34s} n={len(x)} — замало"); return None
        cells = [x[x[grp] == k][col] for k in keys]; ok = all(len(c) >= 200 and c.mean() > 0 for c in cells)
        print(f"  {nm:34s} n={len(x):6d} ({100*len(x)/len(X):3.0f}%) · у плюс {100*(x[col]>0).mean():.0f}% · ${x[col].mean():+.2f} на угоду" + (f" (при 0,04%: {x[fee2].mean():+.2f})" if fee2 else "") + " [" + " | ".join(f"{c.mean():+.2f}" if len(c) >= 50 else "—" for c in cells) + "]" + ("   <<< ПЛЮС У КОЖНОМУ" if ok else "")); return [c.mean() if len(c) >= 50 else np.nan for c in cells]
    print("  " + " " * 34 + "по: " + " | ".join(str(k) for k in keys)); ln("усі", X); f = ln("BTC за добу за нас", X[X.b > 0]); ln("BTC за нас > 2%", X[X.b > 2]); y = ln("BTC проти нас 0–2%", X[(X.b <= 0) & (X.b >= -2)]); r = ln("BTC проти нас > 2%", X[X.b < -2]); rest = ln("усі, крім «проти > 2%»", X[~(X.b < -2)])
    if r and rest: print("  ФІЛЬТР «проти > 2%»: " + ("КОРИСНИЙ — гірше за решту в кожному" if all(a < b_ for a, b_ in zip(r, rest) if a == a and b_ == b_) else "не стабільний"))
    for sd, nm in ((1, "LONG"), (-1, "SHORT")): ln(nm, X[X.side == sd]); ln(nm + " · BTC за нас", X[(X.side == sd) & (X.b > 0)]); ln(nm + " · BTC проти > 2%", X[(X.side == sd) & (X.b < -2)])
x = pd.read_csv(f"{D}/br_hist_trades.csv.gz").drop_duplicates(); x["b"] = b24(x.ts.to_numpy(), x.side.to_numpy()); x = x[x.b.notna()]
for k in (1, 2, 3): x[f"u{k}"] = 10 * (x[f"o1_{k}"] - 0.001 / (x.stop_pct / 100)); x[f"m{k}"] = 10 * (x[f"o1_{k}"] - 0.0004 / (x.stop_pct / 100))
table(x, "u2", "y", "B&R «як є», M15, ціль 2R", "m2"); table(x, "u1", "y", "B&R «як є», ціль 1R", "m1"); table(x, "u3", "y", "B&R «як є», ціль 3R", "m3")
x["ev"] = pd.to_datetime(x.ts, unit="s", utc=True).dt.tz_convert("Europe/Kyiv").dt.hour >= 16; x["wf"] = pd.to_datetime(x.ts, unit="s", utc=True).dt.tz_convert("Europe/Kyiv").dt.dayofweek.isin([2, 3, 4])
print("\nB&R, поєднання (ціль 2R, по роках):")
for nm, m in (("BTC за нас + вечір 16–24", (x.b > 0) & x.ev), ("BTC за нас + ср–пт", (x.b > 0) & x.wf), ("BTC за нас > 2% + за трендом", (x.b > 2) & (x.trend == 1)), ("BTC за нас + за трендом + спокійна", (x.b > 0) & (x.trend == 1) & (x.calm == 1)), ("за трендом", x.trend == 1), ("проти тренду", x.trend == -1)):
    z = x[m]; print(f"  {nm:36s} n={len(z):6d} · ${z.u2.mean():+.2f} (при 0,04%: {z.m2.mean():+.2f}) [" + " | ".join(f"{z[z.y==y].u2.mean():+.2f}" for y in sorted(x.y.unique())) + "]")
b = pd.read_csv(f"{D}/bounce_trades.csv.gz"); b["b"] = b24(b.te.to_numpy(), b.side.to_numpy()); b = b[b.b.notna()]; b["u2"] = 10 * (b.r2 - 0.001 / (b.sp / 100))
table(b, "u2", "P", "ВІДСКОК після зливу (широкий журнал), ціль 2R")
