"""READ-ONLY. ІДЕЯ ВЛАСНИЦІ: «СТЕЛЯ Є, А ПІДЛОГИ НЕМАЄ» (05.12.2026: «на картці біткоїна пише — дна немає, є лише стеля; значить кожен відскок вгору — можливість продажу;
так само для LONG, поки не сформується боковик — це треба використати; шукай можливості підняти частку виграшних і зменшити просадку»). Записано ДО запуску. ГІПОТЕЗА.
РІВНІ — ТОЧНО ЯК НА КАРТЦІ «Біткоїн зараз» (office_lev.btc_now): office_day_levels.find_levels на денних свічках (до 800 закритих днів до дня входу), сильні = touch ≥ 10 або w ≥ 3;
  «підлога» = найближча сильна зона нижче ціни, «стеля» — вище; ціна = закриття попереднього дня. Окремо — рівні самої монети (та сама функція).
ГРУПИ (G1–G8; бік угоди фіксований): G1 LONG, у BTC немає підлоги · G2 SHORT, у BTC немає стелі · G3 LONG, у монети немає підлоги · G4 SHORT, у монети немає стелі ·
  G5 LONG, підлога BTC далі ніж 10% · G6 SHORT, стеля BTC далі ніж 10% · G7 SHORT, у BTC немає підлоги («продавати відскоки») · G8 LONG, у BTC немає стелі ·
  ДОДАНО ДО ЗАПУСКУ (на випадкових цінах «немає підлоги» майже не трапляється — у рівнях є мінімум минулого року): G9 LONG, підлога BTC далі ніж 5% · G10 SHORT, стеля BTC далі ніж 5% ·
  G11 SHORT, підлога BTC далі ніж 10% (є куди падати) · G12 LONG, стеля BTC далі ніж 10% (є куди рости). Поправка — на 24 перевірки.
СИГНАЛИ: СВІНГ (swmfe_trades, перераховано на годинних, як side_flip_lab) і ІНТРАДЕЙ (td_signals, 15-хвилинки). Витрати 0,10% + 0,05% (+0,05% на стопах), ризик $10.
ДІЇ: як є · не брати · перевернути (протилежний бік, та сама відстань стопа і ціль у R). Показуємо: угод, частка виграшних, $ на угоду, рахунок (угод/міс, усього, падіння, найгірший місяць).
ЧЕСНА ПЕРЕВІРКА: зсув стану в часі (усі зсуви 90…період − 90 днів), поправка на 24 перевірки (p ≤ 0,05 ÷ 24). «ПІДТВЕРДЖЕНО» = гірше/краще в кожному році (n ≥ 30) і p ≤ порогу.
Використання: floor_lab.py SW_TRADES TD_SIG CANDLES_15M_DIR"""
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


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../..")))
import office_day_levels as ol
# ---------- рівні: підлога / стеля по днях ----------
DAYS = {}
for s, a in H1.items():
    g = pd.DataFrame(a, columns=["t", "h", "l", "c"]); g["d"] = (g.t // 86400).astype(int); g = g.groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"))
    DAYS[s] = g[g.n >= 20]
D0 = min(int(g.index.min()) for g in DAYS.values()); NDAY = max(int(g.index.max()) for g in DAYS.values()) - D0 + 1
COL = {s: i for i, s in enumerate(sorted(DAYS))}; FL = np.full((NDAY, len(COL)), np.nan); CE = np.full((NDAY, len(COL)), np.nan)   # відстань до підлоги / стелі в частках; inf — немає
for s, g in DAYS.items():
    dl = [{"t": float(d) * 86400, "o": float(r.c), "h": float(r.h), "l": float(r.l), "c": float(r.c)} for d, r in zip(g.index, g.itertuples())]; idx = g.index.to_numpy()
    for k in range(60, len(dl)):
        px = dl[k - 1]["c"]
        try: zs = [z for z in ol.find_levels(dl[max(0, k - 800):k]) if z["touch"] >= 10 or z["w"] >= 3]
        except Exception: continue
        below = [z["hi"] for z in zs if z["hi"] < px]; above = [z["lo"] for z in zs if z["lo"] > px]
        FL[idx[k] - D0, COL[s]] = (px - max(below)) / px if below else np.inf; CE[idx[k] - D0, COL[s]] = (min(above) - px) / px if above else np.inf
pr(f"рівні пораховано: {len(COL)} монет · BTC без підлоги {100*np.mean(np.isinf(FL[:, COL['BTCUSDT']][~np.isnan(FL[:, COL['BTCUSDT']])])):.0f}% днів, без стелі {100*np.mean(np.isinf(CE[:, COL['BTCUSDT']][~np.isnan(CE[:, COL['BTCUSDT']])])):.0f}% днів")
OFFS = np.arange(90, NDAY - 90); PMAX = 0.05 / 24; BI = COL["BTCUSDT"]


def stats(u, tout):
    if len(u) == 0: return dict(n=0, nm=0, tot=0, dd=0, worst=0, neg=0)
    o = np.argsort(tout); dd = np.cumsum(np.asarray(u)[o]); dd = (dd - np.maximum.accumulate(dd)).min(); mo = pd.Series(np.asarray(u)).groupby(pd.to_datetime(np.asarray(tout), unit="s").to_period("M")).sum()
    months = (np.nanmax(tout) - np.nanmin(tout)) / 86400 / 30.44
    return dict(n=len(u), nm=len(u) / months, tot=float(np.sum(u)), dd=float(dd), worst=float(mo.min()), neg=float((mo < 0).mean() * 100))
fmt = lambda s: f"угод {s['n']} ({s['nm']:.0f}/міс) · усього ${s['tot']:+,.0f} · падіння ${s['dd']:,.0f} · найгірший місяць ${s['worst']:+,.0f} · мінусових міс. {s['neg']:.0f}%".replace(",", " ")
GN = {"G1": "LONG, у BTC немає підлоги", "G2": "SHORT, у BTC немає стелі", "G3": "LONG, у монети немає підлоги", "G4": "SHORT, у монети немає стелі",
      "G5": "LONG, підлога BTC далі ніж 10%", "G6": "SHORT, стеля BTC далі ніж 10%", "G7": "SHORT, у BTC немає підлоги («продавати відскоки»)", "G8": "LONG, у BTC немає стелі",
      "G9": "LONG, підлога BTC далі ніж 5%", "G10": "SHORT, стеля BTC далі ніж 5%", "G11": "SHORT, підлога BTC далі ніж 10% (є куди падати)", "G12": "LONG, стеля BTC далі ніж 10% (є куди рости)"}


def analyse(df, label):
    df = df[df.sym.isin(COL)].reset_index(drop=True); DI = df.d.to_numpy() - D0; ok = (DI >= 0) & (DI < NDAY); df = df[ok].reset_index(drop=True); DI = DI[ok]
    CI = df.sym.map(COL).to_numpy(); SD = df.side.to_numpy()
    def mask(g, off):
        k = (DI + off) % NDAY; fb, cb, fc, cc = FL[k, BI], CE[k, BI], FL[k, CI], CE[k, CI]
        return {"G1": np.isinf(fb) & (SD > 0), "G2": np.isinf(cb) & (SD < 0), "G3": np.isinf(fc) & (SD > 0), "G4": np.isinf(cc) & (SD < 0),
                "G5": (fb > 0.10) & (SD > 0), "G6": (cb > 0.10) & (SD < 0), "G7": np.isinf(fb) & (SD < 0), "G8": np.isinf(cb) & (SD > 0),
                "G9": (fb > 0.05) & (SD > 0), "G10": (cb > 0.05) & (SD < 0), "G11": (fb > 0.10) & (SD < 0), "G12": (cb > 0.10) & (SD > 0)}[g]
    base = stats(df.u.to_numpy(), df.t_out.to_numpy())
    pr(f"\n===== {label}: ЯК Є — {fmt(base)} · виграшних {100*(df.u > 0).mean():.0f}%")
    for g in GN:
        m = mask(g, 0); a, rest = df[m], df[~m]
        if len(a) < 30: pr(f"\n  {g} {GN[g]}: n={len(a)} — замало"); continue
        obs = a.u.mean() - rest.u.mean(); sh = []; shr = []
        for o in OFFS:
            mm = mask(g, int(o))
            if 30 <= mm.sum() <= len(mm) - 30: sh.append(df.u[mm].mean() - df.u[~mm].mean()); shr.append(df.ur[mm].mean())
        sh, shr = np.array(sh), np.array(shr); pb = (sh <= obs).mean(); pg = (sh >= obs).mean(); prv = (shr >= a.ur.mean()).mean()
        ys = [y for y in sorted(a.y.unique()) if (a.y == y).sum() >= 30]; by = [a[a.y == y].u.mean() - rest[rest.y == y].u.mean() for y in ys]; byr = [a[a.y == y].ur.mean() for y in ys]
        bad = len(ys) >= 3 and pb <= PMAX and all(x < 0 for x in by); good = len(ys) >= 3 and pg <= PMAX and all(x > 0 for x in by); rev = len(ys) >= 3 and prv <= PMAX and all(x > 0 for x in byr)
        skip = stats(rest.u.to_numpy(), rest.t_out.to_numpy()); flip = stats(np.r_[rest.u.to_numpy(), a.ur.to_numpy()], np.r_[rest.t_out.to_numpy(), a.t_out.to_numpy()])
        pr(f"\n  {g} {GN[g]}: {len(a)} угод ({100*len(a)/len(df):.0f}%) · виграшних {100*(a.u > 0).mean():.0f}% (решта {100*(rest.u > 0).mean():.0f}%) · ${a.u.mean():+.2f} на угоду (решта ${rest.u.mean():+.2f})"
           f" · ПЕРЕВЕРНУТО: виграшних {100*(a.ur > 0).mean():.0f}%, ${a.ur.mean():+.2f} · чесна перевірка: гірше випадково {100*pb:.1f}%, краще випадково {100*pg:.1f}%, перевернуті {100*prv:.1f}%")
        pr(f"     по роках (мінус решта): " + " ".join(f"{y}:{x:+.2f}" for y, x in zip(ys, by)) + " · перевернуті: " + " ".join(f"{y}:{x:+.2f}" for y, x in zip(ys, byr))
           + ("   <<< ГІРШЕ — ПІДТВЕРДЖЕНО" if bad else "") + ("   <<< КРАЩЕ — ПІДТВЕРДЖЕНО" if good else "") + ("   <<< ПЕРЕВЕРТАТИ — ПІДТВЕРДЖЕНО" if rev else ""))
        pr(f"     рахунок НЕ БРАТИ:    {fmt(skip)} · виграшних {100*(rest.u > 0).mean():.0f}%"); pr(f"     рахунок ПЕРЕВЕРНУТИ: {fmt(flip)}")


analyse(SW, "СВІНГ (42 монети, 2022–2026)")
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
analyse(TD, "ІНТРАДЕЙ (12 монет, 2024–2026)")
