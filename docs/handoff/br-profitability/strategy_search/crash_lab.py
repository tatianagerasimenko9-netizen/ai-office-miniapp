"""READ-ONLY. ХТО ЗАРОБЛЯЄ ПІСЛЯ ОБВАЛУ (10.12.2026, власниця: «бути на стороні того, хто заробляє, і в LONG, і в SHORT»). Раніше: ТОП-МОНЕТИ ДНЯ (пампи/дампи) НА ВСІХ USDT-Ф'ЮЧЕРСАХ BINANCE (07.12.2026, власниця: «перевір на всіх монетах»). Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА.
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

# Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА. «Після обвалу» = BTC за 20 днів ≤ −15% (на вчорашньому закритті). Денні свічки, усі USDT-ф'ючерси з обігом ≥ $20 млн.
# Ризик $10 на угоду, витрати 0,15% (+0,05% на стопі). Показуємо угод, $ на угоду, % у плюсі, 2022–24 / 2025–26, скільки на місяць обвалу.
#  A «Розворот після капітуляції» (LONG): монета за 10 днів ≤ −25%, і сьогодні закрилась ВИЩЕ вчорашнього максимуму (перший сильний день). Стоп — під мінімум 10 днів; ціль 2 стопи; до 5 днів.
#  A2 те саме, лише BTC сам закрився вище вчорашнього максимуму того ж дня (ринок розвертається разом).
#  B «Шорт мертвого відскоку»: монета після обвалу відскочила ≥ 15% від 10-денного дна за ≤ 5 днів і сьогодні закрилась НИЖЧЕ вчорашнього мінімуму. Стоп — над максимумом відскоку; ціль 2 стопи; до 5 днів.
#  C «Фандинг» (хто платить): LONG, коли середній фандинг монети за 3 дні < −0,01% (шорти платять лонгам — натовп у SHORT), після обвалу; стоп 1,5 ATR, ціль 2 стопи, до 3 днів.
#  C2 дзеркало поза обвалом: SHORT, коли фандинг > +0,05% (натовп у LONG) і BTC за 20 днів ≥ +15%.
#  D «Боковик після обвалу» на BTC/ETH/SOL/BNB/XRP: 10-денний коридор після дна; LONG у нижній чверті, SHORT у верхній, стоп за межею коридору, ціль середина, до 4 днів.
B_ = DATA.get("BTCUSDT"); B_ = B_ if B_ is not None else next(iter(DATA.values())); BC = pd.Series(B_.c.values, index=(B_.t // 86400).astype(int)); BH = pd.Series(B_.h.values, index=BC.index)
c20 = BC / BC.shift(20) - 1
def crash(day): return (day - 1) in c20.index and c20.get(day - 1, 0) <= -0.15
def boom(day): return (day - 1) in c20.index and c20.get(day - 1, 0) >= 0.15
FR = {}
def load_fr(s):
    if os.environ.get("RF_FAKE"): return s, None
    rows = []
    d = dt.date(2022, 1, 1)
    while d <= dt.date(2026, 11, 1):
        ym = d.strftime("%Y-%m"); raw = get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{ym}.zip")
        if raw:
            try:
                for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-fundingRate-{ym}.csv").decode().splitlines():
                    p = ln.split(",")
                    try: rows.append((int(p[0]) // 1000, float(p[2])))
                    except Exception: pass
            except Exception: pass
        d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    if not rows: return s, None
    f = pd.DataFrame(rows, columns=["t", "r"]); f["d"] = (f.t // 86400).astype(int); return s, f.groupby("d").r.mean()
liq = sorted(DATA, key=lambda s: -DATA[s].qv.tail(365).mean())[:80]
with ThreadPoolExecutor(16) as ex:
    for s, f in ex.map(load_fr, liq):
        if f is not None: FR[s] = f
pr(f"фандинг завантажено: {len(FR)} монет")
def cost_(how, rp): return (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp
def walkd(h, l, c, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return sd * (c[j] - e) / risk, "time"
T = []
for s, d in DATA.items():
    if s == "BTCUSDT" or len(d) < 150: continue
    o, h, l, c, qv = d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.qv.to_numpy(); day = (d.t // 86400).astype(int).to_numpy()
    pc = np.r_[c[0], c[:-1]]; atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    fr = FR.get(s); fr3 = fr.rolling(3).mean() if fr is not None else None
    lastA = lastB = lastC = -99
    for i in range(30, len(c) - 2):
        if qv[i] < 2e7 or not np.isfinite(atr[i]): continue
        dd = day[i]; cr = crash(dd); y = pd.Timestamp(int(dd) * 86400, unit="s").year
        lo10 = l[i - 9:i + 1].min(); hi10 = h[i - 9:i + 1].max()
        def add(kind, sd, e, slv, tpv, n):
            rp = abs(e - slv) / e
            if rp < 0.004 or rp > 0.6 or sd * (e - slv) <= 0 or sd * (tpv - e) <= 0: return
            Rv, how = walkd(h, l, c, i + 1, n, sd, e, slv, tpv); T.append(dict(kind=kind, s=s, y=y, u=10 * (Rv - cost_(how, rp)), cr=cr))
        if cr and i - lastA >= 5 and c[i] / c[i - 10] - 1 <= -0.25 and c[i] > h[i - 1]:
            e = c[i]; slv = lo10 * 0.995; add("A розворот після капітуляції (LONG)", 1, e, slv, e + 2 * (e - slv), 5)
            if dd in BH.index and (dd - 1) in BH.index and BC.loc[dd] > BH.loc[dd - 1]: add("A2 розворот разом з BTC (LONG)", 1, e, slv, e + 2 * (e - slv), 5)
            lastA = i
        if cr and i - lastB >= 5:
            k = int(np.argmin(l[i - 9:i + 1])) + i - 9
            if i - k <= 5 and i > k and h[k:i + 1].max() / l[k] - 1 >= 0.15 and c[i] < l[i - 1]:
                e = c[i]; slv = h[k:i + 1].max() * 1.005; add("B шорт мертвого відскоку (SHORT)", -1, e, slv, e - 2 * (slv - e), 5); lastB = i
        if fr3 is not None and i - lastC >= 3 and (dd - 1) in fr3.index:
            f_ = fr3.get(dd - 1, np.nan)
            if cr and f_ < -0.0001: e = c[i]; add("C фандинг від'ємний після обвалу (LONG)", 1, e, e - 1.5 * atr[i], e + 3 * atr[i], 3); lastC = i
            elif boom(dd) and f_ > 0.0005: e = c[i]; add("C2 фандинг дуже додатній після злету (SHORT)", -1, e, e + 1.5 * atr[i], e - 3 * atr[i], 3); lastC = i
# D боковик після обвалу на великих
for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"):
    if s not in DATA: continue
    d = DATA[s]; h, l, c = d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(); day = (d.t // 86400).astype(int).to_numpy(); last = -99
    for i in range(30, len(c) - 4):
        if not crash(day[i]) or i - last < 3: continue
        top, bot = h[i - 9:i + 1].max(), l[i - 9:i + 1].min(); w = top - bot
        if w <= 0 or w / bot > 0.35: continue
        y = pd.Timestamp(int(day[i]) * 86400, unit="s").year; mid = (top + bot) / 2
        for sd, cond, slv in ((1, c[i] <= bot + 0.25 * w, bot - 0.1 * w), (-1, c[i] >= top - 0.25 * w, top + 0.1 * w)):
            if not cond: continue
            e = c[i]; rp = abs(e - slv) / e
            if rp < 0.004 or sd * (mid - e) <= 0: continue
            Rv, how = walkd(h, l, c, i + 1, 4, sd, e, slv, mid); T.append(dict(kind="D боковик після обвалу (BTC/ETH/SOL/BNB/XRP)", s=s, y=y, u=10 * (Rv - cost_(how, rp)), cr=True)); last = i
T = pd.DataFrame(T); mcr = sum(1 for dd in BC.index if crash(dd)) / 30.4
pr(f"\n=== ХТО ЗАРОБЛЯЄ ПІСЛЯ ОБВАЛУ (усі ф'ючерси; днів «після обвалу» ≈ {mcr*30.4:.0f}, ≈ {mcr:.1f} міс.) ===")
if len(T):
    for k, g in T.groupby("kind"):
        late = g.y >= 2025
        pr(f"  {k}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100*(g.u > 0).mean():.0f}% · разом ${g.u.sum():+,.0f} · 2022–24 ${g[~late].u.mean():+.2f} ({(~late).sum()}) / 2025–26 ${g[late].u.mean():+.2f} ({late.sum()})".replace(",", " "))
        pr("     по роках: " + " · ".join(f"{y}: ${x.u.mean():+.2f} ({len(x)})" for y, x in g.groupby("y")))
