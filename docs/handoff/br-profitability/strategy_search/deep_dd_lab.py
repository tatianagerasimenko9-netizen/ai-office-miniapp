"""READ-ONLY. ГЛИБОКА ПРОСАДКА BTC: ЧИ ВІДСКОКИ ЧАСТІШЕ ПРОДАЮТЬ, І ЧИ ПІДСИЛЮЮТЬСЯ SHORT / ПЕРЕВЕРНУТИЙ СВІНГ (06.12.2026, власниця: «прорахуй, скільки ще ціна падатиме;
чи можна з історії взяти застереження, що поки будь-який відскок — продовження падіння, і тоді перевернуті сигнали ще сильніші»). Записано ДО запуску. ГІПОТЕЗА.
СТАНИ BTC (на день входу, денні закриття): D30 — нижче максимуму 90 днів на ≥ 30%; D40 — на ≥ 40%; KAP — 60 днів після «капітуляції» (як capit_lab: −40% від максимуму 90 днів
  і день ≤ −8% або 3 дні ≤ −15%).
ГРУПИ: СВІНГ LONG (звичайні), СВІНГ SHORT, ПЕРЕВЕРНУТИЙ СВІНГ (LONG RSI2 у боковику → SHORT), ВІДСКОК (живі правила, bounce_feat_wide). $ на угоду в стані / поза ним, по роках;
  чесна перевірка зсувом стану в часі (поріг 0,05 ÷ 12). Окремо: ВІДСКОК у стані D40 — чи гірше (відскоки продають?).
ВІДСКОКИ BTC У СТАНІ D40: кожен відскок ≥ 10% від локального мінімуму (мінімум 10 днів) — чи оновила ціна мінімум протягом 30 днів після відскоку (так = «відскок продали»), проти тих самих
  відскоків поза станом.
ДОПОВНЕННЯ 06.12.2026 (власниця: «а якщо СВІНГ брати лише ср–пт — усе одно мінус?»): DOWSPLIT=1 — СВІНГ LONG/SHORT окремо ср–пт та інші дні (той самий поріг).
Використання: deep_dd_lab.py SW_TRADES BOUNCE_FEAT_WIDE"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]); BNF = pd.read_csv(sys.argv[2]); pr = lambda *a: print(*a, flush=True)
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




b = H1["BTCUSDT"]; BT, BC = b[:, 0], b[:, 3]
BD = pd.Series(BC, index=(BT // 86400).astype(int)).groupby(level=0).last(); BH = pd.Series(b[:, 1], index=(BT // 86400).astype(int)).groupby(level=0).max()
BL = pd.Series(b[:, 2], index=(BT // 86400).astype(int)).groupby(level=0).min()
D0 = int(BD.index.min()); NDAY = int(BD.index.max()) - D0 + 1; C = BD.reindex(range(D0, D0 + NDAY)).ffill(); HH90 = BH.reindex(C.index).ffill(); BLW = BL.reindex(C.index).ffill()
dd = (C / HH90.rolling(90, min_periods=30).max() - 1).to_numpy(); r1 = C.pct_change().to_numpy(); r3 = C.pct_change(3).to_numpy()
KAP = np.zeros(NDAY, bool); last = -999
for i in range(NDAY):
    if dd[i] <= -0.4 and (r1[i] <= -0.08 or r3[i] <= -0.15) and i - last >= 60: last = i; KAP[i:i + 61] = True
ST = {"D30 BTC нижче максимуму 90 днів на ≥ 30%": dd <= -0.30, "D40 BTC нижче максимуму 90 днів на ≥ 40%": dd <= -0.40, "KAP 60 днів після капітуляції": KAP}
DOWSPLIT = os.environ.get("DOWSPLIT") == "1"
pr(f"Днів у стані: " + " · ".join(f"{k.split()[0]} {int(np.nansum(v))}" for k, v in ST.items()))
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



def flat30(d):
    k = d - D0
    if k < 30 or k >= NDAY: return False
    c_ = C.to_numpy()[k - 30:k + 1]; ch = c_[-1] / c_[0] - 1; er = abs(np.log(c_[-1] / c_[0])) / max(1e-12, np.abs(np.diff(np.log(c_))).sum()); return abs(ch) < 0.08 or er < 0.15
SW["flat"] = [flat30(int(d)) for d in SW.d]; fl = (SW.sig == "rsi2") & (SW.side > 0) & SW.flat
_dow = pd.to_datetime(SW.t_in, unit="s").dt.day_of_week.isin([2, 3, 4]).to_numpy()
_g = np.where(fl, "ПЕРЕВЕРНУТИЙ СВІНГ", np.where(SW.side > 0, "СВІНГ LONG", "СВІНГ SHORT"))
_g = np.where(DOWSPLIT & ~fl, np.char.add(_g.astype(str), np.where(_dow, " ср–пт", " інші дні")), _g)
G = pd.DataFrame({"grp": _g, "u": np.where(fl, SW.ur, SW.u), "d": SW.d.astype(int), "y": SW.y})
E = BNF[(BNF.K >= 1) & (BNF.F == 2) & (BNF["T"] == 1) & BNF.grp.isin(["S", "C"])]
G = pd.concat([G, pd.DataFrame({"grp": "ВІДСКОК", "u": E.usd.to_numpy(), "d": (E.tf // 86400).astype(int).to_numpy() - 1, "y": pd.to_datetime(E.tf, unit="s").dt.year.to_numpy()})], ignore_index=True)
G = G[(G.d >= D0) & (G.d < D0 + NDAY)].reset_index(drop=True); DI = G.d.to_numpy() - D0; OFFS = np.arange(90, NDAY - 90); PMAX = 0.05 / 12
for sn, S in ST.items():
    pr(f"\n== {sn}")
    for g in (("СВІНГ LONG ср–пт", "СВІНГ LONG інші дні", "СВІНГ SHORT ср–пт", "СВІНГ SHORT інші дні") if DOWSPLIT else ()) + ("СВІНГ LONG", "СВІНГ SHORT", "ПЕРЕВЕРНУТИЙ СВІНГ", "ВІДСКОК"):
        gm = (G.grp == g).to_numpy(); m = gm & S[DI]; a, r_ = G[m], G[gm & ~S[DI]]
        if len(a) < 30: pr(f"  {g:20s} n={len(a)} — замало"); continue
        obs = a.u.mean() - r_.u.mean(); sh = []
        for o in OFFS:
            mm = gm & S[(DI + o) % NDAY]
            if mm.sum() >= 30: sh.append(G.u[mm].mean() - G.u[gm & ~mm].mean())
        sh = np.array(sh); pb, pg = (sh <= obs).mean(), (sh >= obs).mean()
        ys = [y for y in sorted(a.y.unique()) if (a.y == y).sum() >= 20]; by = [a[a.y == y].u.mean() for y in ys]
        mark = "   <<< КРАЩЕ — ПІДТВЕРДЖЕНО" if (pg <= PMAX and len(ys) >= 2 and all(x > 0 for x in by)) else ("   <<< ГІРШЕ — ПІДТВЕРДЖЕНО" if (pb <= PMAX and len(ys) >= 2 and all(x < 0 for x in by)) else "")
        pr(f"  {g:20s} у стані {len(a):5d} угод · ${a.u.mean():+.2f} на угоду, виграшних {100*(a.u > 0).mean():.0f}% (поза станом ${r_.u.mean():+.2f}) · випадково краще {100*pg:.1f}% / гірше {100*pb:.1f}% · по роках " + " ".join(f"{y}:{x:+.2f}" for y, x in zip(ys, by)) + mark)
# відскоки BTC
cc = C.to_numpy(); ll = BLW.to_numpy(); out = {True: [], False: []}; i = 10
while i < NDAY - 31:
    lo_i = i - 10 + int(np.argmin(ll[i - 10:i + 1]))
    if cc[i] >= ll[lo_i] * 1.10 and cc[i - 1] < ll[lo_i] * 1.10:
        sold = bool(np.min(ll[i + 1:i + 31]) < ll[lo_i]); out[bool(dd[i] <= -0.40)].append((i, sold, cc[i + 30] / cc[i] - 1)); i += 15
    else: i += 1
pr("\n== Відскоки BTC ≥ 10% від мінімуму 10 днів: чи оновила ціна мінімум протягом 30 днів («відскок продали»)")
for k, nm in ((True, "у глибокій просадці (≥ 40% від максимуму 90 днів)"), (False, "решта")):
    v = out[k]
    if v: pr(f"  {nm}: {len(v)} відскоків · продали {100*np.mean([x[1] for x in v]):.0f}% · ціна через 30 днів {100*np.mean([x[2] for x in v]):+.0f}% · дати: " + ", ".join(pd.Timestamp((D0 + x[0]) * 86400, unit='s').strftime('%d.%m.%y') + ('↓' if x[1] else '↑') for x in v[:30]))
