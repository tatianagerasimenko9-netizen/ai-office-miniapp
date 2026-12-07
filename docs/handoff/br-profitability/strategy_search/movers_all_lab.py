"""READ-ONLY. ТОП-МОНЕТИ ДНЯ (пампи/дампи) НА ВСІХ USDT-Ф'ЮЧЕРСАХ BINANCE (07.12.2026, власниця: «перевір на всіх монетах»). Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА.
Денні свічки data.binance.vision 2022–2026. Використання: movers_all_lab.py swmfe_trades.csv"""
import io, os, re, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
OLD = set(pd.read_csv(sys.argv[1]).sym); pr = lambda *a: print(*a, flush=True)
FEE, SLP = 0.001, 0.0005
TRADFI = {"XAUUSDT", "XAGUSDT", "XPTUSDT", "XPDUSDT", "CLUSDT", "BZUSDT", "NATGASUSDT", "COPPERUSDT", "NVDAUSDT", "TSLAUSDT", "AAPLUSDT", "MSFTUSDT", "AMZNUSDT", "GOOGLUSDT", "METAUSDT",
          "MSTRUSDT", "COINUSDT", "HOODUSDT", "NFLXUSDT", "BABAUSDT", "SPCXUSDT", "PLTRUSDT", "AMDUSDT", "INTCUSDT", "QQQUSDT", "SPYUSDT", "CRCLUSDT", "PAXGUSDT", "XAUTUSDT"}
def get(url, tries=5):
    for k in range(tries):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
def listing(prefix):
    out, marker = [], ""
    while True:
        raw = get(f"https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix={prefix}&marker={marker}")
        if not raw: break
        t = raw.decode(); ps = re.findall(r"<Prefix>([^<]+)</Prefix>", t)[1:] + re.findall(r"<Key>([^<]+)</Key>", t); out += ps
        if "<IsTruncated>true</IsTruncated>" not in t or not ps: break
        marker = ps[-1]
    return out
if os.environ.get("RF_FAKE"):
    SY = sorted(OLD)[:6] + ["AAAUSDT", "BBBUSDT", "XAUUSDT"]
else:
    SY = sorted({p.rstrip("/").split("/")[-1] for p in listing("data/futures/um/monthly/klines/")})
    SY = [s for s in SY if s.endswith("USDT") and "_" not in s]
pr(f"символів USDT-ф'ючерсів: {len(SY)}")
if len(SY) < 50 and not os.environ.get("RF_FAKE"): pr("СПИСОК СИМВОЛІВ НЕ ОТРИМАНО — зупинка"); sys.exit(1)

def months(s):
    ks = listing(f"data/futures/um/monthly/klines/{s}/1d/")
    ms = sorted({m.group(1) for k in ks for m in [re.search(r"-1d-(\d{4}-\d{2})\.zip$", k)] if m})
    return [m for m in ms if "2021-12" <= m <= "2026-11"]
def load(s):
    if os.environ.get("RF_FAKE"):
        rg = np.random.default_rng(abs(hash(s)) % 1000); n_ = 365 * 4; t_ = 1640995200 + 86400 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.05, n_)))
        return s, pd.DataFrame({"t": t_, "o": np.r_[c_[0], c_[:-1]], "h": c_ * 1.03, "l": c_ * 0.97, "c": c_, "qv": 5e7})
    rows = []
    for ym in months(s):
        raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1d/{s}-1d-{ym}.zip")
        if not raw: continue
        try:
            for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1d-{ym}.csv").decode().splitlines():
                p = ln.split(",")
                try: rows.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[7])))
                except Exception: pass
        except Exception: pass
    if not rows: return s, None
    d = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "qv"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    return s, d
with ThreadPoolExecutor(24) as ex: DATA = {s: d for s, d in ex.map(load, [x for x in SY if x not in TRADFI]) if d is not None and len(d) >= 120}
pr(f"завантажено денних: {len(DATA)} монет")
B = DATA.get("BTCUSDT")
BC = pd.Series(B.c.values, index=(B.t // 86400).astype(int)) if B is not None else None
BM = BC.rolling(200, min_periods=150).mean() if BC is not None else None
def reg(day):
    if BC is None or day not in BC.index or pd.isna(BM.get(day, np.nan)) or day - 30 not in BC.index: return "—"
    c_ = BC.loc[day - 30:day].to_numpy(); ch = c_[-1] / c_[0] - 1; er = abs(np.log(c_[-1] / c_[0])) / max(1e-12, np.abs(np.diff(np.log(c_))).sum())
    if abs(ch) < 0.08 or er < 0.15: return "боковик"
    return "бик" if BC.loc[day] > BM.loc[day] else "ведмідь"
rows = []
for s, d in DATA.items():
    if s == "BTCUSDT": continue
    tr = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1)
    x = pd.DataFrame({"s": s, "day": (d.t // 86400).astype(int), "i": np.arange(len(d)), "ch": d.c / d.c.shift(1) - 1, "atr": tr.rolling(14).mean(), "qv": d.qv, "age": np.arange(len(d))})
    rows.append(x)
M = pd.concat(rows, ignore_index=True).dropna()
M = M[(M.age >= 60) & (M.qv >= 2e7)]
M["up"] = M.groupby("day").ch.rank(ascending=False); M["dn"] = M.groupby("day").ch.rank(ascending=True)
def walk(d, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(d), i0 + n)):
        if (d.l.iat[j] <= sl) if sd > 0 else (d.h.iat[j] >= sl): return -1.0, "sl", j
        if (d.h.iat[j] >= tp) if sd > 0 else (d.l.iat[j] <= tp): return sd * (tp - e) / risk, "tp", j
    j = min(len(d), i0 + n) - 1; return sd * (d.c.iat[j] - e) / risk, "time", j
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp
T = []
for r in M[((M.up <= 5) & (M.ch >= 0.15)) | ((M.dn <= 5) & (M.ch <= -0.15))].itertuples():
    d = DATA[r.s]; mv = 1 if r.ch > 0 else -1; i = int(r.i)
    if i + 2 >= len(d): continue
    big = "наші ~60" if r.s in OLD else "інші"
    for mode in ("продовження", "розворот", "розворот після підтвердження"):
        sd = mv if mode == "продовження" else -mv; k = i
        if mode == "розворот після підтвердження":                     # наступний день закрився проти руху → вхід на його закритті
            k = i + 1
            if not ((d.c.iat[k] < d.o.iat[k]) if mv > 0 else (d.c.iat[k] > d.o.iat[k])): continue
        e = d.c.iat[k]; risk = 1.5 * r.atr; rp = risk / e
        if rp < 0.005 or rp > 0.6: continue
        Rv, how, j = walk(d, k + 1, 3, sd, e, e - sd * risk, e + sd * 2 * risk)
        T.append(dict(s=r.s, grp=big, kind=f"{'зростання' if mv > 0 else 'падіння'} → {mode}", day=int(r.day), y=pd.Timestamp(int(r.day) * 86400, unit="s").year,
                      u=10 * (Rv - cost(how, rp)), ch=r.ch, reg=reg(int(r.day))))
T = pd.DataFrame(T)
pr(f"\n=== ТОП-МОНЕТИ ДНЯ НА ВСІХ Ф'ЮЧЕРСАХ BINANCE (рух за добу ≥15%, ТОП-5, обіг ≥ $20 млн, монеті ≥ 60 днів; стоп 1,5 ATR, ціль 2 стопи, до 3 діб; $10 ризик) ===")
if len(T):
    for k, g in T.groupby("kind"):
        pr(f"  {k}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100*(g.u > 0).mean():.0f}% · разом ${g.u.sum():+,.0f} · 2022–24 ${g[g.y <= 2024].u.mean():+.2f} / 2025–26 ${g[g.y >= 2025].u.mean():+.2f}".replace(",", " "))
        pr("     " + " · ".join(f"{gr} {len(x)} ${x.u.mean():+.2f}" for gr, x in g.groupby("grp")) + " │ " + " · ".join(f"{rg} {len(x)} ${x.u.mean():+.2f}" for rg, x in g.groupby("reg")))
        pr("     рух: " + " · ".join(f"{lab_} {len(x)} ${x.u.mean():+.2f} [{x[x.y <= 2024].u.mean():+.2f}/{x[x.y >= 2025].u.mean():+.2f}]" for lab_, x in
                               ((lab_, g[(g.ch.abs() >= a) & (g.ch.abs() < b)]) for lab_, a, b in (("15–30%", .15, .30), ("30–60%", .30, .60), ("60%+", .60, 99))) if len(x)))
