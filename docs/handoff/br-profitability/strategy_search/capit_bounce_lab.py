"""READ-ONLY. ПІСЛЯ КАПІТУЛЯЦІЇ: НАСКІЛЬКИ ВЕЛИКІ ВІДСКОКИ ДО ДНА І ЧИ ВИГІДНО ПРОДАВАТИ ВІДСКОК (06.12.2026, власниця: «прорахуй, який максимальний відскок буває після
капітуляції — і використовувати будь-який відскок як продовження падіння, SHORT»). Записано ДО запуску. ГІПОТЕЗА.
ДАНІ: 42 монети СВІНГ + BTC, годинні свічки Binance 2021-09…2026-11 → 4 год і доба. ПОДІЯ (монета окремо): закриття дня на ≥ 40% нижче максимуму 90 днів І (день ≤ −8% або 3 дні ≤ −15%),
  не частіше раз на 60 днів на монету.
ЧАСТИНА 1. Розміри відскоків: від дня події до дна (мінімум за 90 днів після) — найбільший відскок від поточного мінімуму (у %) ДО дна; і скільки ще впала від ціни події до дна.
ЧАСТИНА 2. «ПРОДАТИ ВІДСКОК»: протягом 30 днів після події, щойно 4-год закриття ≥ поточний мінімум × (1 + k), k ∈ {8, 12, 16}% → SHORT за закриттям; Stop Loss = вхід × (1 + 0,6k);
  ціль = поточний мінімум (повтор дна) або на 5% нижче (нове дно); до 30 днів; стоп першим; витрати 0,10% + 0,05% (+0,05% на стопах); ризик $10. Одна угода на подію.
  Дзеркально для порівняння: «КУПИТИ ВІДСКОК» (LONG за тим самим закриттям, стоп = поточний мінімум × 0,97, ціль 2R).
  КОНТРОЛЬ: SHORT у випадковий 4-год бар того самого 30-денного вікна з тими самими стопом і ціллю у % (зерно 4).
  «ПРАЦЮЄ» = плюс у кожному році з n ≥ 20 і краще за контроль; окремо BTC/ETH/SOL і решта.
Використання: capit_bounce_lab.py SW_TRADES"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]); pr = lambda *a: print(*a, flush=True)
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



def walk(h, l, c, i0, n, side, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if side > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if side > 0 else (l[j] <= tp): return side * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return side * (c[j] - e) / risk, "time"
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp
RNG = np.random.default_rng(4); P1 = []; T = []
for s, a in H1.items():
    g = pd.DataFrame(a, columns=["t", "h", "l", "c"]); g["b"] = (g.t // 14400) * 14400
    h4 = g.groupby("b").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(); t4 = h4.b.to_numpy(float); H4, L4, C4 = h4.h.to_numpy(), h4.l.to_numpy(), h4.c.to_numpy()
    g["d"] = (g.t // 86400).astype(int); dd_ = g.groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")); dd_ = dd_[dd_.index.to_series().diff().fillna(1) <= 3]
    D, Hd, Ld, Cd = dd_.index.to_numpy(), dd_.h.to_numpy(), dd_.l.to_numpy(), dd_.c.to_numpy(); n = len(Cd)
    hi90 = pd.Series(Hd).rolling(90, min_periods=60).max().to_numpy(); last = -999
    for i in range(90, n - 2):
        r1 = Cd[i] / Cd[i - 1] - 1; r3 = Cd[i] / Cd[i - 3] - 1
        if not (Cd[i] / hi90[i] - 1 <= -0.40 and (r1 <= -0.08 or r3 <= -0.15) and i - last >= 60): continue
        last = i; e_ts = (D[i] + 1) * 86400; y = pd.Timestamp(e_ts, unit="s").year
        seg = slice(i + 1, min(n, i + 91)); lows = Ld[seg]; highs = Hd[seg]
        if len(lows) < 10: continue
        kb = int(np.argmin(lows)); bottom = lows[kb]; runlo = np.minimum.accumulate(np.r_[Ld[i], lows[:kb + 1]])[1:]; mb = float(np.max(highs[:kb + 1] / runlo - 1)) if kb > 0 else 0.0
        P1.append((s, y, Cd[i], bottom / Cd[i] - 1, kb + 1, mb))
        j0 = int(np.searchsorted(t4, e_ts)); j1 = min(len(C4), j0 + 180)
        for k in (0.08, 0.12, 0.16):
            m = Cd[i]; trig = None
            for j in range(j0, j1):
                m = min(m, L4[j])
                if C4[j] >= m * (1 + k): trig = j; break
            if trig is None: continue
            e = C4[trig]; rp = 0.6 * k
            for tgn, tp in (("повтор дна", m), ("нове дно −5%", m * 0.95)):
                R, how = walk(H4, L4, C4, trig + 1, 180, -1, e, e * (1 + rp), tp)
                jr = int(RNG.integers(j0, j1)); ec = C4[jr]; Rc, hc = walk(H4, L4, C4, jr + 1, 180, -1, ec, ec * (1 + rp), ec * (tp / e))
                T.append((s, y, k, tgn, "SHORT", 10 * (R - cost(how, rp)), 10 * (Rc - cost(hc, rp))))
            sl = m * 0.97; rpl = (e - sl) / e
            if rpl > 0.003:
                R, how = walk(H4, L4, C4, trig + 1, 180, 1, e, sl, e + 2 * (e - sl)); T.append((s, y, k, "2R", "LONG", 10 * (R - cost(how, rpl)), np.nan))
P = pd.DataFrame(P1, columns=["s", "y", "px", "fall", "days", "maxb"])
pr(f"ЧАСТИНА 1. Капітуляцій по монетах: {len(P)} (BTC {int((P.s == 'BTCUSDT').sum())})")
for nm, z in (("усі монети", P), ("BTC, ETH, SOL", P[P.s.isin(['BTCUSDT', 'ETHUSDT', 'SOLUSDT'])])):
    if len(z) == 0: continue
    q = lambda x, p: 100 * np.nanpercentile(x, p)
    pr(f"  {nm}: ще впала до дна — медіана {q(z.fall, 50):+.0f}% (чверть випадків глибше {q(z.fall, 25):+.0f}%, найглибше {100*z.fall.min():+.0f}%) · до дна днів — медіана {z.days.median():.0f}"
       f" · найбільший відскок ДО дна — медіана {q(z.maxb, 50):.0f}%, у 3 з 4 випадків ≤ {q(z.maxb, 75):.0f}%, у 9 з 10 ≤ {q(z.maxb, 90):.0f}%, найбільший {100*z.maxb.max():.0f}%")
for r in P[P.s == "BTCUSDT"].itertuples(): pr(f"    BTC {r.y}: ціна {r.px:,.0f} → ще {100*r.fall:+.0f}% за {r.days} дн, найбільший відскок до дна {100*r.maxb:.0f}%".replace(",", " "))
X = pd.DataFrame(T, columns=["s", "y", "k", "tg", "side", "u", "uc"])
pr("\nЧАСТИНА 2. ПРОДАТИ / КУПИТИ ВІДСКОК після капітуляції ($ на угоду при ризику $10; «навмання» — SHORT у випадковий момент того самого вікна)")
for side in ("SHORT", "LONG"):
    for k in (0.08, 0.12, 0.16):
        for tg in (("повтор дна", "нове дно −5%") if side == "SHORT" else ("2R",)):
            z = X[(X.side == side) & (X.k == k) & (X.tg == tg)]
            if len(z) < 20: continue
            ys = [y for y in sorted(z.y.unique()) if (z.y == y).sum() >= 20]; by = [z[z.y == y].u.mean() for y in ys]
            ctl = z.uc.mean() if side == "SHORT" else np.nan
            ok = len(ys) >= 2 and all(b > 0 for b in by) and (side == "LONG" or all(z[z.y == y].u.mean() > z[z.y == y].uc.mean() for y in ys))
            big = z[z.s.isin(["BTCUSDT", "ETHUSDT", "SOLUSDT"])]
            pr(f"  {side} відскок {int(k*100)}% · ціль {tg}: {len(z)} угод · ${z.u.mean():+.2f} на угоду · виграшних {100*(z.u > 0).mean():.0f}%" + (f" · навмання ${ctl:+.2f}" if side == "SHORT" else "")
               + f" · BTC/ETH/SOL ${big.u.mean():+.2f} ({len(big)}) · по роках " + " ".join(f"{y}:{b:+.2f}({(z.y == y).sum()})" for y, b in zip(ys, by)) + ("   <<< ПРАЦЮЄ" if ok else ""))
