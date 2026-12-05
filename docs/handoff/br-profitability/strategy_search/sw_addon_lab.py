"""READ-ONLY. СВІНГ: УВІЙШЛИ ОДРАЗУ, А ЯКЩО ЦІНА ВІДКОТИЛАСЬ — ВІДКРИТИ ЩЕ ОДНУ УГОДУ (05.12.2026, власниця: «якщо відкат спрацьовує у 78% — брати ще раз;
або позначати на картці: коли ціна дійде туди, можна відкрити ще раз»). Записано ДО запуску. ГІПОТЕЗА.
УГОДИ: СВІНГ swmfe_trades (42 монети, 2022–2026), перераховано на годинних (як side_flip_lab: вхід — закриття години перед входом, та сама відстань стопа, Take Profit 6R, до 240 год,
  стоп першим). ДОДАТКОВА УГОДА: якщо протягом 72 год (до стопа чи цілі першої) ціна дійшла до L = вхід − напрям × k × відстань стопа (k = 0,25 і 0,5) — друга угода за L
  з ТИМИ САМИМИ Stop Loss і Take Profit, ризик $10 на новій відстані; закривається разом із першою (стоп / ціль / 240 год від першого входу).
ГРУПИ: усі сигнали · ADX доби монети > 30 · ADX ≤ 30 · LONG / SHORT.
КОНТРОЛЬ: друга угода за ринком у випадкову годину перших 72 год (якщо перша ще відкрита), ті самі стоп і ціль, ризик $10 (зерно 3).
ВИТРАТИ: 0,10% + 0,05% (+0,05% на стопах). Показуємо: скільки разів відкрилась друга угода, $ на неї, по роках, і рахунок «лише перша» / «перша + друга»
  (угод на місяць, усього, найбільше падіння, найгірший місяць, мінусових місяців).
«ПРАЦЮЄ» = друга угода в плюсі в кожному році (n ≥ 50), краща за контроль у кожному році, і на рахунку прибуток / падіння не гірше, ніж «лише перша».
Використання: sw_addon_lab.py SW_TRADES"""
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



def walk(h, l, c, i0, i1, side, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i1)):
        if (l[j] <= sl) if side > 0 else (h[j] >= sl): return -1.0, "sl", j
        if (h[j] >= tp) if side > 0 else (l[j] <= tp): return side * (tp - e) / risk, "tp", j
    j = min(len(c), i1) - 1; return side * (c[j] - e) / risk, "time", j
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp
SW["t_in"] = SW.ts + 14400; SW["d"] = (SW.t_in // 86400).astype(int) - 1; rows = []; RNG = np.random.default_rng(3)
for s, G in SW.groupby("sym"):
    if s not in H1: continue
    a = H1[s]; t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
    for q in G.itertuples():
        i = int(np.searchsorted(t, q.t_in))
        if i < 1 or i + 2 >= len(t) or abs(t[i] - q.t_in) > 60: continue
        sd = int(q.side); e = c[i - 1]; risk = e * q.risk_pct; sl = e - sd * risk; tp = e + sd * 6 * risk; end = i + 240
        R, how, jx = walk(h, l, c, i, end, sd, e, sl, tp); out = dict(idx=q.Index, u=10 * (R - cost(how, q.risk_pct)), t_out=t[jx] + 3600)
        for k in (0.25, 0.5):
            L = e - sd * k * risk; fill = None
            for j in range(i, min(jx + 1, i + 72)):
                if (l[j] <= L) if sd > 0 else (h[j] >= L): fill = j; break
            if fill is None: out[f"a{k}"] = np.nan; continue
            rp2 = (L - sl) * sd / L
            if (l[fill] <= sl) if sd > 0 else (h[fill] >= sl): out[f"a{k}"] = 10 * (-1.0 - cost("sl", rp2)); continue
            R2, h2, _ = walk(h, l, c, fill + 1, end, sd, L, sl, tp); out[f"a{k}"] = 10 * (R2 - cost(h2, rp2))
        jr = int(RNG.integers(i, i + 72))
        if jr < jx:
            e2 = c[jr]; rp3 = (e2 - sl) * sd / e2
            if rp3 > 0.0005: R3, h3, _ = walk(h, l, c, jr + 1, end, sd, e2, sl, tp); out["ac"] = 10 * (R3 - cost(h3, rp3))
            else: out["ac"] = np.nan
        else: out["ac"] = np.nan
        rows.append(out)
P = pd.DataFrame(rows).set_index("idx"); SW = SW.join(P, how="inner")
AD = {}
for s, a in H1.items():
    g = pd.DataFrame(a, columns=["t", "h", "l", "c"]); g["d"] = (g.t // 86400).astype(int); g = g.groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    h, l, c = g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy(); up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0); pc = np.r_[c[0], c[:-1]]
    tr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).ewm(alpha=1 / 14, adjust=False).mean()
    pdi = pd.Series(pdm).ewm(alpha=1 / 14, adjust=False).mean() / tr; mdi = pd.Series(mdm).ewm(alpha=1 / 14, adjust=False).mean() / tr
    AD[s] = pd.Series((100 * abs(pdi - mdi) / (pdi + mdi).replace(0, np.nan)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(), index=g.index)

SW["adx"] = [AD[r.sym].get(r.d, np.nan) if r.sym in AD else np.nan for r in SW.itertuples()]


def stats(u, tout):
    u, tout = np.asarray(u, float), np.asarray(tout, float); o = np.argsort(tout); e = np.cumsum(u[o]); dd = (e - np.maximum.accumulate(e)).min()
    mo = pd.Series(u).groupby(pd.to_datetime(tout, unit="s").to_period("M")).sum(); months = (tout.max() - tout.min()) / 86400 / 30.44
    return dict(n=len(u), nm=len(u) / months, tot=u.sum(), dd=dd, worst=mo.min(), neg=100 * (mo < 0).mean())
fmt = lambda s: f"угод {s['n']} ({s['nm']:.0f}/міс) · усього ${s['tot']:+,.0f} · падіння ${s['dd']:,.0f} · прибуток/падіння {s['tot']/abs(s['dd']):.1f} · найгірший місяць ${s['worst']:+,.0f} · мінусових міс. {s['neg']:.0f}%".replace(",", " ")
pr(f"СВІНГ: {len(SW)} угод · перша угода ${SW.u.mean():+.2f} на угоду")
for gname, m in (("усі сигнали", SW.u.notna()), ("ADX > 30 (монета вже в сильному русі)", SW.adx > 30), ("ADX ≤ 30", SW.adx <= 30), ("LONG", SW.side > 0), ("SHORT", SW.side < 0)):
    Z = SW[m]; base = stats(Z.u, Z.t_out); pr(f"\n== {gname}: {len(Z)} сигналів · лише перша угода: {fmt(base)}")
    for k in (0.25, 0.5):
        col = f"a{k}"; f = Z[col].notna(); A = Z[f]; ys = [y for y in sorted(A.y.unique()) if (A.y == y).sum() >= 50]
        by = [A[A.y == y][col].mean() for y in ys]; cy = [Z[(Z.y == y) & Z.ac.notna()].ac.mean() for y in ys]
        tt = A[col].mean() / (A[col].std() / np.sqrt(len(A))) if len(A) > 2 else 0
        both = stats(np.r_[Z.u.to_numpy(), A[col].to_numpy()], np.r_[Z.t_out.to_numpy(), A.t_out.to_numpy()])
        ok = len(ys) >= 4 and all(x > 0 for x in by) and all(x > y for x, y in zip(by, cy)) and both["tot"] / abs(both["dd"]) >= base["tot"] / abs(base["dd"])
        pr(f"  відкат {k} стопа: друга угода відкрилась {100*f.mean():.0f}% разів · ${A[col].mean():+.2f} на неї (t={tt:+.1f}) · виграшних {100*(A[col] > 0).mean():.0f}% · навмання ${Z.ac.mean():+.2f}"
           f" · по роках: " + " ".join(f"{y}:{x:+.2f}/{c_:+.2f}" for y, x, c_ in zip(ys, by, cy)) + ("   <<< ПРАЦЮЄ" if ok else ""))
        pr(f"     рахунок «перша + друга»: {fmt(both)}")
