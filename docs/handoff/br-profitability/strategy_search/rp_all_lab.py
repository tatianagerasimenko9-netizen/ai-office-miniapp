"""READ-ONLY. ПОВТОР НА ВСІХ Ф'ЮЧЕРСАХ BINANCE (06.12.2026, власниця: «прогнати на всіх існуючих монетах, ф'ючерсах, акціях, золоті, нафті»). Записано ДО запуску. ГІПОТЕЗА.
ДАНІ: усі USDT-ф'ючерси з data.binance.vision (список — з каталогу сховища), годинні свічки 2022-01…2026-11 → повні 4-год бари.
СВІНГ відтворено точно як office_td/swing.signals (3 рукави за трендом MA200 на 4 год; стоп 3 ATR(14), ціль 6R, до 60 барів; одна позиція на монету; суперечливі сигнали — пропуск;
  стоп ≥ 0,05% ціни; потрібно ≥ 230 барів історії). ПОВТОР — точно як office_td/repeat.py (СВІНГ SHORT ≥5R; закриття вище 0,618 відскоку; повернення нижче ≤ 3 дн; стоп +0,25; ціль пів шляху; до 60 дн);
  також ≥3R для більшої вибірки. Витрати 0,10% + 0,05% (+0,05% на стопах); ризик $10.
ГРУПИ: «42 монети СВІНГу» (як досі), «інші крипто», «метали, нафта, газ, акції» (список нижче). Режим BTC (бик / ведмідь / боковик — як у all_lab) і день тижня входу.
«ПІДТВЕРДЖЕНО на нових монетах» = «інші крипто» ≥5R: плюс у 2022–24 і 2025–26 (n ≥ 15 кожен), без п'ятниці плюс.
Використання: rp_all_lab.py swmfe_trades.csv"""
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
    ks = listing(f"data/futures/um/monthly/klines/{s}/1h/")
    ms = sorted({m.group(1) for k in ks for m in [re.search(r"-1h-(\d{4}-\d{2})\.zip$", k)] if m})
    ms = [m for m in ms if "2021-12" <= m <= "2026-11"]
    if not ms:                                                                       # каталог не віддався — пробуємо всі місяці
        d = dt.date(2021, 12, 1); ms = []
        while d <= dt.date(2026, 11, 1): ms.append(d.strftime("%Y-%m")); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return ms
def load(s):
    if os.environ.get("RF_FAKE"):
        rg = np.random.default_rng(abs(hash(s)) % 1000); n_ = 24 * 365 * 4; t_ = 1640995200 + 3600 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.008, n_)))
        return s, np.c_[t_, c_ * 1.004, c_ * 0.996, c_]
    rows = []
    for ym in months(s):
        raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip")
        if not raw: continue
        try:
            for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1h-{ym}.csv").decode().splitlines():
                p = ln.split(",")
                try: rows.append((int(p[0]) // 1000, float(p[2]), float(p[3]), float(p[4])))
                except Exception: pass
        except Exception: pass
    return s, (np.array(sorted(set(rows))) if rows else None)
def h4(a):
    g = pd.DataFrame(a, columns=["t", "h", "l", "c"]); g["b"] = (g.t // 14400) * 14400
    q = g.groupby("b").agg(n=("t", "size"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(); q = q[q.n == 4]
    return q.b.to_numpy(float), q.h.to_numpy(), q.l.to_numpy(), q.c.to_numpy()
def rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
ev = lambda s: (np.nan_to_num(s.astype(float)) > 0) & ~np.r_[False, (np.nan_to_num(s.astype(float)) > 0)[:-1]]
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp
def walk(h, l, c, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, "sl", j
        if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk, "tp", j
    j = min(len(c), i0 + n) - 1; return sd * (c[j] - e) / risk, "time", j
def process(s, a):
    t, H, L, C = h4(a); n = len(C)
    if n < 260: return [], []
    S = pd.Series; m200 = S(C).rolling(200).mean().to_numpy(); up, dn = C > m200, C < m200
    hi20 = S(H).rolling(20).max().shift(1).to_numpy(); lo20 = S(L).rolling(20).min().shift(1).to_numpy(); r2 = rsi(C, 2)
    mb = S(C).rolling(20).mean().to_numpy(); sb = S(C).rolling(20).std().to_numpy(); ub, lb = mb + 2 * sb, mb - 2 * sb
    pc = np.r_[C[0], C[:-1]]; A = S(np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))).rolling(14).mean().to_numpy()
    Ls = ev(C > hi20) & up | ev((r2 < 10) & up) | ev((C < lb) & up); Ss = ev(C < lo20) & dn | ev((r2 > 90) & dn) | ev((C > ub) & dn)
    sw, rp = [], []; busy = -1
    for i in range(230, n - 2):
        if i <= busy or not np.isfinite(A[i]) or Ls[i] == Ss[i]: continue
        sd = 1 if Ls[i] else -1; e = C[i]; R = 3 * A[i]
        if R / e < 0.0005: continue
        sl0, tp0 = e - sd * R, e + sd * 6 * R
        Rv, how, end = walk(H, L, C, i + 1, 60, sd, e, sl0, tp0); busy = end
        sw.append((s, t[i], sd, 10 * (Rv - cost(how, R / e))))
        if sd != -1: continue
        for K in (3, 5):
            m = e; jk = None
            for j in range(i + 1, end + 1):
                m = min(m, L[j])
                if (e - m) / R >= K: jk = j; break
            if jk is None: continue
            jm, mm = jk, m
            for j in range(jk + 1, end + 1):
                if L[j] < mm: mm, jm = L[j], j
            imp = e - mm; Z = mm + 0.618 * imp; jb = None; W1 = min(n, jm + 361)
            for j in range(jm + 1, W1):
                if L[j] < mm: break
                if C[j] > Z: jb = j; break
            if jb is None: continue
            for q in range(jb + 1, min(W1, jb + 19)):
                if C[q] < Z:
                    ent = C[q]; slv = Z + 0.25 * imp; tpv = (ent + mm) / 2; rpp = (slv - ent) / ent
                    if rpp >= 0.003:
                        Rr, hr, _ = walk(H, L, C, q + 1, 360, -1, ent, slv, tpv); tin = t[q] + 14400
                        rp.append((s, K, tin, 10 * (Rr - cost(hr, rpp))))
                    break
    return sw, rp
SWR, RPR = [], []; BTC = None; nd = 0
with ThreadPoolExecutor(24) as ex:
    for s, a in ex.map(load, SY):
        if a is None or len(a) < 1200: continue
        nd += 1
        if s == "BTCUSDT": BTC = a
        x, y = process(s, a); SWR += x; RPR += y
pr(f"монет з достатньою історією: {nd}")
grp = lambda s: "метали, нафта, газ, акції" if s in TRADFI else ("42 монети СВІНГу" if s in OLD else "інші крипто")
W = pd.DataFrame(SWR, columns=["s", "t", "sd", "u"]); W["g"] = W.s.map(grp); W["y"] = pd.to_datetime(W.t, unit="s").dt.year
X = pd.DataFrame(RPR, columns=["s", "K", "t", "u"]); X["g"] = X.s.map(grp); X["y"] = pd.to_datetime(X.t, unit="s").dt.year; X["dow"] = pd.to_datetime(X.t, unit="s").dt.day_of_week
reg = {}
if BTC is not None:
    bd = pd.Series(BTC[:, 3], index=(BTC[:, 0] // 86400).astype(int)).groupby(level=0).last(); ma = bd.rolling(200, min_periods=150).mean()
    def r3(ts):
        d = int(ts // 86400) - 1; k = bd.index.searchsorted(d, side="right") - 1
        if k < 200 or pd.isna(ma.iloc[k]): return "—"
        c = bd.iloc[k - 30:k + 1].to_numpy(); ch = c[-1] / c[0] - 1; path = np.abs(np.diff(np.log(c))).sum()
        if abs(ch) < 0.08 or (path > 0 and abs(np.log(c[-1] / c[0])) / path < 0.15): return "боковик"
        return "бик" if bd.iloc[k] > ma.iloc[k] else "ведмідь"
    X["reg"] = [r3(v) for v in X.t]
else: X["reg"] = "—"
F_ = lambda z: f"${z.u.mean():+.2f} ({len(z)}, {100*(z.u > 0).mean():.0f}%)" if len(z) else "—"
pr("\nСВІНГ (для довідки): " + " · ".join(f"{g} — монет {z.s.nunique()}, угод {len(z)}, {F_(z)}" for g, z in W.groupby("g")))
for g in ("42 монети СВІНГу", "інші крипто", "метали, нафта, газ, акції"):
    for K in (5, 3):
        z = X[(X.g == g) & (X.K == K)]
        if not len(z): pr(f"\n{g} · ПОВТОР ≥{K}R: угод немає"); continue
        nf = z[z.dow != 4]; a, b = nf[nf.y <= 2024], nf[nf.y >= 2025]
        ok = g == "інші крипто" and K == 5 and len(a) >= 15 and len(b) >= 15 and a.u.mean() > 0 and b.u.mean() > 0
        pr(f"\n{g} · ПОВТОР ≥{K}R: усі {F_(z)} · БЕЗ П'ЯТНИЦІ {F_(nf)} · 2022–24 {F_(a)} · 2025–26 {F_(b)} · монет {z.s.nunique()}" + ("   <<< ПІДТВЕРДЖЕНО на нових монетах" if ok else ""))
        pr("   по роках (без пт): " + " · ".join(f"{y}: {F_(nf[nf.y == y])}" for y in sorted(nf.y.unique())))
        pr("   режим (без пт): " + " · ".join(f"{r}: {F_(nf[nf.reg == r])}" for r in ("ведмідь", "боковик", "бик")))
        pr("   день тижня: " + " · ".join(f"{w}: {F_(z[z.dow == i])}" for i, w in enumerate(["пн", "вт", "ср", "чт", "пт", "сб", "нд"])))
        if g != "42 монети СВІНГу" and K == 5: pr("   найкращі / найгірші монети: " + ", ".join(f"{s.replace('USDT','')} {v:+.0f}" for s, v in nf.groupby("s").u.sum().sort_values().iloc[[0, 1, 2, -3, -2, -1]].items()) if nf.s.nunique() >= 6 else "")
