"""READ-ONLY. БОКОВИК BTC: НЕ БРАТИ ЧИ ПЕРЕВЕРНУТИ? ПОРОГИ. ЗАПІЗНІЛИЙ ВХІД (05.12.2026, власниця: «якщо у боковику купівля на відкаті програє — чому не брати SHORT?
перевір і для LONG навпаки; покажи цифри — скільки угод, просадка; і для інтрадею; прорахуй м'якші пороги; як не запізнюватись з входом?»). Записано ДО запуску. ГІПОТЕЗА.
Продовження DH (кандидат № 1 «відкат RSI2, LONG, коли BTC 30 днів іде боком», кандидат № 2 «ADX монети > 30»).
ДАНІ: СВІНГ — swmfe_trades.csv (тип входу, бік, відстань стопа); результат ПЕРЕРАХОВАНО на годинних свічках Binance (вхід — закриття години перед входом, Stop Loss — та сама
  відстань, Take Profit 6R, до 240 год, стоп першим); ІНТРАДЕЙ — td_signals.py (12 монет, 2024–2026), 15-хвилинки, до 48 год. Витрати: 0,10% + 0,05% (+0,05% на стопах). Ризик $10.
БОКОВИК BTC: за W днів до входу |зміна BTC| < X або прямота руху < E. Основний: W=30, X=8%, E=0,15 (як DG/DH). Сітка: W ∈ {20, 30, 45} × X ∈ {5, 8, 12}% × E ∈ {0,10; 0,15; 0,20}.
ГРУПИ: K1 відкат RSI2 LONG у боковику · K2 усі LONG у боковику · K3 відкат RSI2 SHORT у боковику · K4 усі SHORT у боковику; ІНТРАДЕЙ: T1 LONG у боковику · T2 SHORT у боковику.
ДІЇ: як є · НЕ БРАТИ · ПЕРЕВЕРНУТИ (протилежний бік, та сама відстань стопа і ціль у R, той самий час утримання).
ПОКАЗУЄМО ДЛЯ РАХУНКУ: угод на місяць, усього $, найбільше падіння (закриті угоди), найгірший місяць, мінусових місяців.
ЧЕСНА ПЕРЕВІРКА: зсув стану BTC у часі (усі зсуви 90…весь період − 90 днів); p — частка зсувів, де група така сама погана або гірша. «ПІДТВЕРДЖЕНО» для основного означення:
  гірше в кожному році (n ≥ 30) і p ≤ 0,05 ÷ 6 (шість груп); для перевернутих — плюс у кожному році і p ≤ 0,05 ÷ 6. Сітка — лише щоб побачити, чи результат тримається, не для вибору.
ЗАПІЗНІЛИЙ ВХІД (ADX доби монети > 30 і > 40): як є · не брати · лімітний вхід на відкаті: ціна повернулась на 0,25 або 0,5 відстані стопа протягом 72 год → вхід там, той самий
  Stop Loss і Take Profit (ризик $10 на новій відстані); не дочекались — пропуск.
Використання: side_flip_lab.py SW_TRADES TD_SIG CANDLES_15M_DIR"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]); TDS = pd.read_csv(sys.argv[2]); CD15 = sys.argv[3]; pr = lambda *a: print(*a, flush=True)
FEE, SLP = 0.001, 0.0005; SYMS = sorted(set(SW.sym) | {"BTCUSDT"})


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
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1h-{ym}.csv").decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 1000, float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out
jobs = []
for s in SYMS:
    d = dt.date(2021, 9, 1)
    while d <= dt.date(2026, 11, 1): jobs.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
H1 = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(1); jobs = []
    for s_ in SYMS:
        n_ = 24 * 365 * 5 + 24 * 150; t_ = 1630454400 + 3600 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.007, n_))); H1[s_] = list(zip(t_, c_ * 1.003, c_ * 0.997, c_))
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, jobs): H1.setdefault(s, []).extend(r)
H1 = {s: np.array(sorted(set(v))) for s, v in H1.items() if v}
pr(f"годинні свічки: {len(H1)} монет")


def walk(h, l, c, i0, n, side, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if side > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if side > 0 else (l[j] <= tp): return side * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return side * (c[j] - e) / risk, "time"
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp


# ---------- СВІНГ: перерахунок як є / перевернуто / лімітний вхід ----------
SW["t_in"] = SW.ts + 14400; rows = []
for s, G in SW.groupby("sym"):
    if s not in H1: continue
    a = H1[s]; t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
    for q in G.itertuples():
        i = int(np.searchsorted(t, q.t_in))
        if i < 1 or i + 2 >= len(t) or abs(t[i] - q.t_in) > 60: continue
        sd = int(q.side); e = c[i - 1]; risk = e * q.risk_pct; sl = e - sd * risk; tp = e + sd * 6 * risk; rp = q.risk_pct
        R, how = walk(h, l, c, i, 240, sd, e, sl, tp); Rr, hr = walk(h, l, c, i, 240, -sd, e, e + sd * risk, e - sd * 6 * risk)
        lim = {}
        for k in (0.25, 0.5):
            L = e - sd * k * risk; fill = None
            for j in range(i, min(len(c), i + 72)):
                if (h[j] >= tp) if sd > 0 else (l[j] <= tp): break
                if (l[j] <= L) if sd > 0 else (h[j] >= L): fill = j; break
            if fill is None: lim[k] = np.nan; continue
            r2 = (L - sl) * sd / L
            if (l[fill] <= sl) if sd > 0 else (h[fill] >= sl): lim[k] = 10 * (-1.0 - cost("sl", r2)); continue
            R2, h2 = walk(h, l, c, fill + 1, 240 - (fill - i), sd, L, sl, tp); lim[k] = 10 * (R2 - cost(h2, r2))
        rows.append(dict(idx=q.Index, u=10 * (R - cost(how, rp)), ur=10 * (Rr - cost(hr, rp)), ul25=lim[0.25], ul50=lim[0.5], t_out=t[min(len(t) - 1, i + 239)] if how == "time" else np.nan))
P = pd.DataFrame(rows).set_index("idx"); SW = SW.join(P, how="inner"); SW["uo"] = 10 * (SW.r - (SLP + np.where(SW.why == "SL", SLP, 0.0)) / SW.risk_pct)
SW["t_out"] = SW.t_in + SW.hold * 14400; SW["d"] = (SW.t_in // 86400).astype(int) - 1
pr(f"СВІНГ: {len(SW)} угод; перерахунок на годинних ${SW.u.mean():+.2f} на угоду (у файлі ${SW.uo.mean():+.2f}; кореляція {SW.u.corr(SW.uo):.2f})")

# ---------- BTC: стан «боковик» ----------
b = H1["BTCUSDT"]; bd = pd.Series(b[:, 3], index=(b[:, 0] // 86400).astype(int)).groupby(level=0).last()
D0 = int(bd.index.min()); NDAY = int(bd.index.max()) - D0 + 1; BC = bd.reindex(range(D0, D0 + NDAY)).ffill().to_numpy(float); LR = np.r_[np.nan, np.abs(np.diff(np.log(BC)))]
def side_arr(W, X, E):
    ch = BC / np.roll(BC, W) - 1; er = np.abs(np.log(BC / np.roll(BC, W))) / pd.Series(LR).rolling(W).sum().to_numpy(); ch[:W] = np.nan
    return (np.abs(ch) < X) | (er < E)
OFFS = np.arange(90, NDAY - 90); PMAX = 0.05 / 6


def stats(u, tout):
    if len(u) == 0: return dict(n=0)
    o = np.argsort(tout); dd = np.cumsum(np.asarray(u)[o]); dd = (dd - np.maximum.accumulate(dd)).min(); mo = pd.Series(np.asarray(u)).groupby(pd.to_datetime(np.asarray(tout), unit="s").to_period("M")).sum()
    months = (np.nanmax(tout) - np.nanmin(tout)) / 86400 / 30.44
    return dict(n=len(u), nm=len(u) / months, tot=float(np.sum(u)), dd=float(dd), worst=float(mo.min()), neg=float((mo < 0).mean() * 100))
fmt = lambda s: f"угод {s['n']} ({s['nm']:.0f}/міс) · усього ${s['tot']:+,.0f} · падіння ${s['dd']:,.0f} · найгірший місяць ${s['worst']:+,.0f} · мінусових міс. {s['neg']:.0f}%".replace(",", " ")


def groups(df, side_flag, kind):
    sd = df.side.to_numpy(); sig = df.sig.to_numpy() if "sig" in df else None
    if kind == "K1": return side_flag & (sig == "rsi2") & (sd > 0)
    if kind == "K2": return side_flag & (sd > 0)
    if kind == "K3": return side_flag & (sig == "rsi2") & (sd < 0)
    if kind == "K4": return side_flag & (sd < 0)
    if kind == "T1": return side_flag & (sd > 0)
    if kind == "T2": return side_flag & (sd < 0)
KN = {"K1": "СВІНГ відкат RSI2 LONG у боковику", "K2": "СВІНГ усі LONG у боковику", "K3": "СВІНГ відкат RSI2 SHORT у боковику", "K4": "СВІНГ усі SHORT у боковику",
      "T1": "ІНТРАДЕЙ LONG у боковику", "T2": "ІНТРАДЕЙ SHORT у боковику"}


def analyse(df, kinds, label):
    DI = df.d.to_numpy() - D0; ok = (DI >= 0) & (DI < NDAY); df = df[ok].reset_index(drop=True); DI = DI[ok]
    look = lambda A, off: A[(DI + off) % NDAY]
    pr(f"\n===== {label}: основне означення боковика (30 днів, < 8% або прямота < 0,15)")
    S0 = side_arr(30, 0.08, 0.15); base = stats(df.u.to_numpy(), df.t_out.to_numpy()); pr(f"  ЯК Є (усі сигнали): {fmt(base)}")
    for k in kinds:
        m = groups(df, look(S0, 0), k); a, rest = df[m], df[~m]
        if len(a) < 30: pr(f"  {KN[k]}: n={len(a)} — замало"); continue
        obs = a.u.mean() - rest.u.mean(); sh = []; shr = []
        for o in OFFS:
            mm = groups(df, look(S0, int(o)), k)
            if 30 <= mm.sum() <= len(mm) - 30: sh.append(df.u[mm].mean() - df.u[~mm].mean()); shr.append(df.ur[mm].mean())
        sh = np.array(sh); shr = np.array(shr); p = (sh <= obs).mean(); pr_ = (shr >= a.ur.mean()).mean()
        ys = [y for y in sorted(a.y.unique()) if (a.y == y).sum() >= 30]; by = [a[a.y == y].u.mean() - rest[rest.y == y].u.mean() for y in ys]; byr = [a[a.y == y].ur.mean() for y in ys]
        bad = len(ys) >= 3 and p <= PMAX and all(x < 0 for x in by); rev = len(ys) >= 3 and pr_ <= PMAX and all(x > 0 for x in byr)
        skip = stats(rest.u.to_numpy(), rest.t_out.to_numpy()); flip = stats(np.r_[rest.u.to_numpy(), a.ur.to_numpy()], np.r_[rest.t_out.to_numpy(), a.t_out.to_numpy()])
        pr(f"\n  {KN[k]}: {len(a)} угод ({len(a)/base['n']*100:.0f}% усіх) · як є ${a.u.mean():+.2f} на угоду (решта ${rest.u.mean():+.2f}) · ПЕРЕВЕРНУТО ${a.ur.mean():+.2f} на угоду"
           f" · чесна перевірка: випадково так само погано {100*p:.1f}%, перевернуті так само добре {100*pr_:.1f}%")
        pr(f"     по роках (як є мінус решта): " + " ".join(f"{y}:{x:+.2f}" for y, x in zip(ys, by)) + " · перевернуті по роках: " + " ".join(f"{y}:{x:+.2f}" for y, x in zip(ys, byr))
           + ("   <<< НЕ БРАТИ — ПІДТВЕРДЖЕНО" if bad else "") + ("   <<< ПЕРЕВЕРТАТИ — ПІДТВЕРДЖЕНО" if rev else ""))
        pr(f"     рахунок НЕ БРАТИ:    {fmt(skip)}"); pr(f"     рахунок ПЕРЕВЕРНУТИ: {fmt(flip)}")
    pr(f"\n  СІТКА ПОРОГІВ ({label}): для кожної групи — угод · $ на угоду як є / перевернуто · різниця «не брати» в $ за весь час · падіння «не брати» (як є {base['dd']:,.0f})".replace(",", " "))
    for k in kinds:
        pr(f"  {KN[k]}")
        for W in (20, 30, 45):
            cells = []
            for X in (0.05, 0.08, 0.12):
                for E in (0.10, 0.15, 0.20):
                    m = groups(df, look(side_arr(W, X, E), 0), k); a, rest = df[m], df[~m]
                    if len(a) < 30: cells.append(f"{int(X*100)}%/{E:.2f}: —"); continue
                    sk = stats(rest.u.to_numpy(), rest.t_out.to_numpy())
                    cells.append(f"{int(X*100)}%/{E:.2f}: {len(a)} · {a.u.mean():+.1f}/{a.ur.mean():+.1f} · {-a.u.sum():+,.0f} · {sk['dd']:,.0f}".replace(",", " "))
            pr(f"    {W} днів: " + " | ".join(cells))


analyse(SW, ("K1", "K2", "K3", "K4"), "СВІНГ (42 монети, 2022–2026)")

# ---------- ІНТРАДЕЙ ----------
trows = []
for s, G in TDS.groupby("sym"):
    try: d = pd.read_csv(f"{CD15}/{s}/15m.csv", usecols=["open_time", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float); h, l, c = (d[k].to_numpy(float) for k in ("high", "low", "close")); busy = 0.0
    for q in G.sort_values("ts").itertuples(index=False):
        if q.ts < busy: continue
        i = int(np.searchsorted(t, q.ts))
        if i >= len(t) - 2 or abs(t[i] - q.ts) > 900: continue
        sd = int(q.side); risk = sd * (q.e - q.sl); rp = risk / q.e; tR = abs(q.tp - q.e) / risk
        R, how = walk(h, l, c, i, 192, sd, q.e, q.sl, q.tp); Rr, hr = walk(h, l, c, i, 192, -sd, q.e, q.e + sd * risk, q.e - sd * tR * risk)
        busy = t[min(len(t) - 1, i + 191)]
        trows.append(dict(sym=s, side=sd, d=int(q.ts // 86400) - 1, y=pd.Timestamp(q.ts, unit="s").year, u=10 * (R - cost(how, rp)), ur=10 * (Rr - cost(hr, rp)), t_out=q.ts + 86400))
TD = pd.DataFrame(trows); pr(f"\nІНТРАДЕЙ: {len(TD)} угод, ${TD.u.mean():+.2f} на угоду (з гіршим виконанням)")
analyse(TD, ("T1", "T2"), "ІНТРАДЕЙ (12 монет, 2024–2026)")

# ---------- ЗАПІЗНІЛИЙ ВХІД ----------
AD = {}
for s, a in H1.items():
    g = pd.DataFrame(a, columns=["t", "h", "l", "c"]); g["d"] = (g.t // 86400).astype(int); g = g.groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    h, l, c = g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy(); up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0); pc = np.r_[c[0], c[:-1]]
    tr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).ewm(alpha=1 / 14, adjust=False).mean()
    pdi = pd.Series(pdm).ewm(alpha=1 / 14, adjust=False).mean() / tr; mdi = pd.Series(mdm).ewm(alpha=1 / 14, adjust=False).mean() / tr
    AD[s] = pd.Series((100 * abs(pdi - mdi) / (pdi + mdi).replace(0, np.nan)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(), index=g.index)
SW["adx"] = [AD[r.sym].get(r.d, np.nan) if r.sym in AD else np.nan for r in SW.itertuples()]
pr("\n===== ЗАПІЗНІЛИЙ ВХІД У СВІНГ (ADX доби монети): $ на угоду і рахунок")
base = stats(SW.u.to_numpy(), SW.t_out.to_numpy()); pr(f"  УСІ СИГНАЛИ ЯК Є: {fmt(base)}")
for thr in (30, 40):
    m = SW.adx > thr; a, rest = SW[m], SW[~m]
    pr(f"\n  ADX > {thr}: {len(a)} угод ({100*len(a)/len(SW):.0f}%) · як є ${a.u.mean():+.2f} (решта ${rest.u.mean():+.2f}) · по роках " + " ".join(f"{y}:{a[a.y == y].u.mean():+.2f}" for y in sorted(a.y.unique())))
    for col, nm in (("ul25", "лімітний вхід на відкаті 0,25 стопа"), ("ul50", "лімітний вхід на відкаті 0,5 стопа")):
        f = a[col].notna(); pr(f"     {nm}: дочекались {100*f.mean():.0f}% · ${a[col][f].mean():+.2f} на угоду (ті самі угоди як є ${a.u[f].mean():+.2f}) · по роках "
                               + " ".join(f"{y}:{a[(a.y == y) & f][col].mean():+.2f}" for y in sorted(a.y.unique())))
        allu = np.r_[rest.u.to_numpy(), a[col][f].to_numpy()]; allt = np.r_[rest.t_out.to_numpy(), a.t_out[f].to_numpy()]; pr(f"       рахунок: {fmt(stats(allu, allt))}")
    pr(f"     НЕ БРАТИ: {fmt(stats(rest.u.to_numpy(), rest.t_out.to_numpy()))}")
