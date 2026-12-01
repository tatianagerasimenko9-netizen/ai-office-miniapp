"""READ-ONLY. ЧИ ХОДЯТЬ МЕТАЛИ, НАФТА, ГАЗ, АКЦІЇ РАЗОМ З БІТКОЇНОМ (01.12.2026, питання власниці: «біткоїн SHORT, а газ LONG — як це взаємодіє? чи біткоїн впливає на все?»).
Записано ДО запуску. Дані: годинні свічки Binance USDT-M (місячні й денні архіви) з дати лістингу кожного інструмента до 30.11.2026. Для порівняння — ETH, SOL.
ЩО РАХУЄМО (для кожного інструмента X):
  K1 кореляція змін ціни X і BTC: за 1 год, 4 год, 1 день (лише спільні години); 1 = завжди разом, 0 = незалежно, −1 = завжди навпаки.
  K2 стабільність: та сама денна кореляція по кварталах (мін … макс).
  K3 «сильні дні біткоїна» (BTC за добу > +3% або < −3%): у скількох відсотках таких днів X рухався в той самий бік і на скільки в середньому.
  K4 «бета»: на скільки % у середньому рухається X, коли BTC рухається на 1% (денна регресія).
Висновок для власниці простими словами: «ходить разом з біткоїном» (денна кореляція > 0,5), «трохи залежить» (0,2–0,5), «живе своїм життям» (< 0,2).
Використання: corr_lab.py OUT.txt"""
import io, sys, zipfile, urllib.request, urllib.error, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XAUUSDT", "XAGUSDT", "CLUSDT", "BZUSDT", "NATGASUSDT", "NVDAUSDT", "SPCXUSDT"]
NAME = {"ETHUSDT": "ефір", "SOLUSDT": "SOL", "XAUUSDT": "золото", "XAGUSDT": "срібло", "CLUSDT": "нафта WTI", "BZUSDT": "нафта Brent", "NATGASUSDT": "газ", "NVDAUSDT": "NVIDIA", "SPCXUSDT": "SpaceX"}


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
    return None


def parse(raw):
    out = []
    if raw:
        z = zipfile.ZipFile(io.BytesIO(raw))
        for ln in z.read(z.namelist()[0]).decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 1000, float(p[4])))
            except Exception: pass
    return out


def job(j):
    s, kind, d = j
    url = (f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{d}.zip" if kind == "m" else f"https://data.binance.vision/data/futures/um/daily/klines/{s}/1h/{s}-1h-{d}.zip")
    return s, parse(get(url))


jobs = []
for s in SYMS:
    d = dt.date(2023, 1, 1)
    while d < dt.date(2026, 11, 1): jobs.append((s, "m", d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    d = dt.date(2026, 11, 1)
    while d <= dt.date(2026, 11, 30): jobs.append((s, "d", d.strftime("%Y-%m-%d"))); d += dt.timedelta(days=1)
P = {}
with ThreadPoolExecutor(24) as ex:
    for s, r in ex.map(job, jobs): P.setdefault(s, []).extend(r)
C = {s: pd.Series(dict(r)).sort_index() for s, r in P.items() if r}
lines = []
pr = lambda x="": (print(x, flush=True), lines.append(x))
b = C["BTCUSDT"]
pr("ЧИ ХОДЯТЬ ІНШІ ІНСТРУМЕНТИ РАЗОМ З БІТКОЇНОМ (Binance, годинні свічки). 1 = завжди разом, 0 = незалежно, −1 = навпаки.")
for s in SYMS[1:]:
    if s not in C: pr(f"\n{NAME[s]}: немає даних"); continue
    x = C[s]; df = pd.concat([b.rename("b"), x.rename("x")], axis=1).dropna()
    if len(df) < 24 * 60: pr(f"\n{NAME[s]}: замало спільних даних ({len(df)} год)"); continue
    t0 = pd.Timestamp(df.index[0], unit="s").strftime("%d.%m.%Y")
    r1 = np.log(df).diff().dropna(); r4 = np.log(df.iloc[::4]).diff().dropna()
    dd = df.copy(); dd.index = pd.to_datetime(dd.index, unit="s"); dly = dd.resample("1D").last().dropna(); rd = np.log(dly).diff().dropna()
    c1, c4, cd = r1.b.corr(r1.x), r4.b.corr(r4.x), rd.b.corr(rd.x)
    q = rd.groupby(rd.index.to_period("Q")).apply(lambda g: g.b.corr(g.x) if len(g) >= 30 else np.nan).dropna()
    beta = np.cov(rd.b, rd.x)[0, 1] / np.var(rd.b) if np.var(rd.b) > 0 else np.nan
    big = rd[rd.b.abs() > 0.03]; same = (np.sign(big.x) == np.sign(big.b)).mean() if len(big) else np.nan
    up, dn = big[big.b > 0], big[big.b < 0]
    verdict = "ходить разом з біткоїном" if cd > 0.5 else ("трохи залежить від біткоїна" if cd > 0.2 else ("живе своїм життям" if cd > -0.2 else "ходить НАВПАКИ біткоїну"))
    pr(f"\n{NAME[s]} (дані з {t0}, днів {len(rd)}): {verdict}")
    pr(f"  кореляція: 1 год {c1:+.2f} · 4 год {c4:+.2f} · день {cd:+.2f} · по кварталах від {q.min():+.2f} до {q.max():+.2f}" if len(q) else f"  кореляція: 1 год {c1:+.2f} · 4 год {c4:+.2f} · день {cd:+.2f}")
    pr(f"  коли біткоїн за день ±1% — {NAME[s]} у середньому {beta:+.2f}%")
    if len(big): pr(f"  сильні дні біткоїна (±3%, {len(big)} днів): в той самий бік {100*same:.0f}% днів · BTC +3% і більше → {NAME[s]} {100*up.x.mean():+.1f}% ({len(up)}) · BTC −3% і більше → {100*dn.x.mean():+.1f}% ({len(dn)})")
open(sys.argv[1], "w").write("\n".join(lines) + "\n")
