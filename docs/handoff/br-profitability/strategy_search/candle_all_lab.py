"""READ-ONLY. СИЛЬНА СВІЧКА І ВІДКАТ У ЇЇ ЗОНУ + РІЗКИЙ ПРОВАЛ НА БИЧАЧОМУ РИНКУ (08.12.2026, ідеї власниці). Раніше: ТОП-МОНЕТИ ДНЯ (пампи/дампи) НА ВСІХ USDT-Ф'ЮЧЕРСАХ BINANCE (07.12.2026, власниця: «перевір на всіх монетах»). Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА.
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

# ---------- 1) СИЛЬНА СВІЧКА СТАРШОГО ТАЙМФРЕЙМУ → ВІДКАТ У ЇЇ ЗОНУ (ідея власниці) ----------
# Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА. Денні (Д) і тижневі (Т, із денних) свічки.
# Сильна свічка: тіло ≥ 2 × ATR14 і закриття у верхній (нижній) чверті діапазону → напрям угоди за свічкою.
# Далі ціна має пройти ВИЩЕ закриття свічки (продовження) хоча б 1 день; потім чекаємо відкат у зону свічки до рівня Фібоначчі від тіла (0,382 / 0,5 / 0,618),
# протягом до 10 барів після свічки. Вхід лімітом на рівні; стоп — за протилежним краєм свічки (low для бичачої) + 0,1 ATR; ціль — максимум після свічки (до відкату);
# якщо ціль < 1 стопа — ціль = 1,5 стопа. До 10 барів. Ризик $10, витрати як скрізь. Окремо: коли BTC над / під MA200, і групи «наші ~60» / «інші».
def cost_(how, rp): return (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp
def run_sc(d, tf, s):
    out = []
    if tf == "Т":
        g = d.assign(w=(d.t // 86400 + 3) // 7).groupby("w").agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
        if len(g) < 40: return out
        d = g
    o, h, l, c, t = d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.t.to_numpy()
    pc = np.r_[c[0], c[:-1]]; atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    n = len(c); busy = -1
    for i in range(20, n - 3):
        if i <= busy or not np.isfinite(atr[i]): continue
        body = c[i] - o[i]; rng = h[i] - l[i]
        if abs(body) < 2 * atr[i] or rng <= 0: continue
        sd = 1 if body > 0 else -1
        if (sd > 0 and (c[i] - l[i]) / rng < 0.75) or (sd < 0 and (h[i] - c[i]) / rng < 0.75): continue
        ext = c[i]; went = False
        for fb in (0.382, 0.5, 0.618):
            lvl = c[i] - sd * fb * abs(body); slv = (l[i] if sd > 0 else h[i]) - sd * 0.1 * atr[i]
            ext = c[i]; went = False; filled = None
            for j in range(i + 1, min(n, i + 11)):
                if not went:
                    if sd * (c[j] - c[i]) > 0 or sd * ((h[j] if sd > 0 else l[j]) - c[i]) > 0: went = True
                    ext = max(ext, h[j]) if sd > 0 else min(ext, l[j])
                    if not went: continue
                if (l[j] <= lvl) if sd > 0 else (h[j] >= lvl): filled = j; break
                ext = max(ext, h[j]) if sd > 0 else min(ext, l[j])
            if filled is None: continue
            risk = abs(lvl - slv); rp = risk / lvl
            if rp < 0.004 or sd * (lvl - slv) <= 0: continue
            tpv = ext if sd * (ext - lvl) >= 1.0 * risk else lvl + sd * 1.5 * risk
            j0 = filled; Rv, how = None, "time"
            for j in range(j0, min(n, j0 + 10)):
                if (l[j] <= slv) if sd > 0 else (h[j] >= slv): Rv, how = -1.0, "sl"; break
                if j > j0 and ((h[j] >= tpv) if sd > 0 else (l[j] <= tpv)): Rv, how = sd * (tpv - lvl) / risk, "tp"; break
            if Rv is None: jj = min(n, j0 + 10) - 1; Rv = sd * (c[jj] - lvl) / risk
            out.append(dict(s=s, tf=tf, fb=fb, sd=sd, t=t[filled], y=pd.Timestamp(int(t[filled]), unit="s").year, u=10 * (Rv - cost_(how, rp)), wait=filled - i))
        busy = i + 3
    return out
SC = []
for s, d in DATA.items():
    if s in ("BTCUSDT",) or len(d) < 200: continue
    for tf in ("Д", "Т"): SC += run_sc(d, tf, s)
SC = pd.DataFrame(SC)
def bull(t):
    if BC is None: return "—"
    k = BC.index.searchsorted(int(t // 86400) - 1, side="right") - 1
    if k < 200 or pd.isna(BM.iloc[k]): return "—"
    return "BTC над MA200" if BC.iloc[k] > BM.iloc[k] else "BTC під MA200"
F_ = lambda z: f"{len(z)} угод · ${z.u.mean():+.2f} · у плюсі {100*(z.u > 0).mean():.0f}%" if len(z) else "—"
pr("\n=== 1) СИЛЬНА СВІЧКА → ВІДКАТ У ЇЇ ЗОНУ (вхід лімітом на рівні Фібоначчі тіла свічки) ===")
if len(SC):
    SC["btc"] = [bull(t) for t in SC.t]; SC["grp"] = np.where(SC.s.isin(OLD), "наші ~60", "інші"); SC["late"] = SC.y >= 2025
    for (tf, fb, sd), z in SC.groupby(["tf", "fb", "sd"]):
        pr(f"  {'денна' if tf == 'Д' else 'тижнева'} · {'LONG після бичачої' if sd > 0 else 'SHORT після ведмежої'} · рівень {fb}: {F_(z)} · 2022–24 ${z[~z.late].u.mean():+.2f} / 2025–26 ${z[z.late].u.mean():+.2f} · "
           + " · ".join(f"{k} {F_(x)}" for k, x in z.groupby("btc")))
        pr("       групи: " + " · ".join(f"{k} {F_(x)}" for k, x in z.groupby("grp")) + " · відкат на барі: " + " · ".join(f"{a}–{b} {F_(z[(z.wait >= a) & (z.wait <= b)])}" for a, b in ((1, 2), (3, 5), (6, 10))))

# ---------- 2) РІЗКИЙ ПРОВАЛ НА БИЧАЧОМУ РИНКУ → LONG; РІЗКИЙ ПАМП НА ВЕДМЕЖОМУ → SHORT (дзеркало ⭐ ВІДСКОК TOP) ----------
# Записано ДО запуску. Денні. Монета за 1–3 дні впала ≥ 15% (виросла ≥ 15% для SHORT), а BTC над MA200 (під MA200 для SHORT).
# Вхід на закритті дня події; стоп 1,5 ATR; ціль 2 стопи; до 3 днів. Окремо: чи BTC у той самий день зробив нове 30-денне дно (вершину).
def walk_d(d, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(d), i0 + n)):
        if (d.l.iat[j] <= sl) if sd > 0 else (d.h.iat[j] >= sl): return -1.0, "sl"
        if (d.h.iat[j] >= tp) if sd > 0 else (d.l.iat[j] <= tp): return sd * (tp - e) / risk, "tp"
    j = min(len(d), i0 + n) - 1; return sd * (d.c.iat[j] - e) / risk, "time"
BL = BC.rolling(30).min() if BC is not None else None; BHh = BC.rolling(30).max() if BC is not None else None
DP = []
for s, d in DATA.items():
    if s == "BTCUSDT" or len(d) < 230: continue
    tr = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1); atr = tr.rolling(14).mean()
    r3 = d.c / d.c.shift(3) - 1; last = -9
    for i in range(30, len(d) - 2):
        if i - last < 5 or not np.isfinite(atr.iat[i]) or d.qv.iat[i] < 2e7: continue
        day = int(d.t.iat[i] // 86400)
        if BC is None or day not in BC.index or pd.isna(BM.get(day, np.nan)): continue
        up200 = BC.loc[day] > BM.loc[day]
        if r3.iat[i] <= -0.15 and up200: sd = 1
        elif r3.iat[i] >= 0.15 and not up200: sd = -1
        else: continue
        e = d.c.iat[i]; risk = 1.5 * atr.iat[i]; rp = risk / e
        if rp < 0.004 or rp > 0.5: continue
        Rv, how = walk_d(d, i + 1, 3, sd, e, e - sd * risk, e + sd * 2 * risk); last = i
        btc_ext = (BC.loc[day] <= BL.loc[day] * 1.001) if sd > 0 else (BC.loc[day] >= BHh.loc[day] * 0.999)
        DP.append(dict(s=s, sd=sd, y=pd.Timestamp(day * 86400, unit="s").year, u=10 * (Rv - cost_(how, rp)), mv=r3.iat[i], btcx=bool(btc_ext), grp="наші ~60" if s in OLD else "інші"))
DP = pd.DataFrame(DP)
pr("\n=== 2) РІЗКИЙ ПРОВАЛ НА БИЧАЧОМУ РИНКУ → LONG / РІЗКИЙ ПАМП НА ВЕДМЕЖОМУ → SHORT (денні, усі ф'ючерси) ===")
if len(DP):
    months = 59.0
    for sd, z in DP.groupby("sd"):
        late = z.y >= 2025
        pr(f"  {'LONG після провалу ≥15% за 3 дні, BTC над MA200' if sd > 0 else 'SHORT після пампу ≥15% за 3 дні, BTC під MA200'}: {F_(z)} · ≈{len(z)/months:.1f} на місяць · 2022–24 ${z[~late].u.mean():+.2f} / 2025–26 ${z[late].u.mean():+.2f}")
        pr("     " + " · ".join(f"{k} {F_(x)}" for k, x in z.groupby("grp")) + " │ BTC теж на 30-денному екстремумі: " + " · ".join(f"{'так' if k else 'ні'} {F_(x)}" for k, x in z.groupby("btcx")))
        pr("     рух: " + " · ".join(f"{a}–{b}% {F_(z[(z.mv.abs() >= a/100) & (z.mv.abs() < b/100)])}" for a, b in ((15, 25), (25, 40), (40, 999))))
