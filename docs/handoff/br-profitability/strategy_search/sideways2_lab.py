"""READ-ONLY. БОКОВИК, ЧАСТИНА 2: ЯК ПОКРАЩИТИ «СИЛЬНІ ПРОТИ СЛАБКИХ» (06.12.2026, власниця: «шукай далі»). Записано ДО запуску. ГІПОТЕЗА; ідея — ЗОВНІШНЄ (моментум між монетами).
Лише тижні, коли на день входу BTC іде боком (btc_flat30). 42 монети, 2022–26, по $400 на монету.
Сітка: дивимось назад 7 / 14 / 30 днів; тримаємо 7 / 14 днів; монет 3 / 5 / 8; ранжування — простий ріст або ріст, поділений на коливання (ризик-скоригований);
  вид — «купити сильні + продати слабкі», «лише купити сильні», «купити сильні + продати біткоїн на ту саму суму» (захист від падіння ринку). Вхід щопонеділка (тримання 14 дн — кожен другий).
Чесність: вибираємо 8 найкращих на 2022–24, показуємо 2025–26 (не бачили при виборі); «ПІДТВЕРДЖЕНО» = 2025–26 у плюсі і плюс у кожному році з ≥ 8 входами.
Використання: sideways2_lab.py swmfe_trades.csv"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]).sort_values("ts"); pr = lambda *a: print(*a, flush=True)
FEE, SLP, TPR, HOLD = 0.001, 0.0005, 6.0, 60; SYMS = sorted(set(SW.sym))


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
    d = dt.date(2021, 12, 1)
    while d <= dt.date(2026, 11, 1): jobs.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
H1 = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(1); jobs = []
    for s_ in SYMS:
        n_ = 24 * 365 * 5; t_ = 1638316800 + 3600 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.007, n_))); H1[s_] = list(zip(t_, c_ * 1.003, c_ * 0.997, c_))
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, jobs): H1.setdefault(s, []).extend(r)
B4 = {}
for s, v in H1.items():
    if not v: continue
    g = pd.DataFrame(sorted(set(v)), columns=["t", "h", "l", "c"]); g["b"] = (g.t // 14400) * 14400
    a = g.groupby("b").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(); B4[s] = (a.b.to_numpy(float), a.h.to_numpy(), a.l.to_numpy(), a.c.to_numpy())
pr(f"4-год свічки: {len(B4)} монет")
_bt, _bh, _bl, _bc = B4["BTCUSDT"]; _dd = pd.Series(_bc, index=(_bt // 86400).astype(int)).groupby(level=0).last(); _sma = _dd.rolling(200, min_periods=150).mean()
_reg = (_dd > _sma).astype(int) - (_dd <= _sma).astype(int); _reg[_sma.isna()] = 0
def regime(ts):
    d = int(ts // 86400) - 1; k = _reg.index.searchsorted(d, side="right") - 1
    return int(_reg.iloc[k]) if k >= 0 else 0
P3 = []; P4 = []
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp


def walk(h, l, c, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return sd * (c[j] - e) / risk, "time"

FD = sys.argv[2] if len(sys.argv) > 2 else ""
def rsi_(c, n):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
DC = {}
for s in B4:
    t4, H, L, C = B4[s]; d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": H, "l": L, "c": C}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")); DC[s] = d
CL = pd.DataFrame({s: d.c for s, d in DC.items()}).sort_index(); BTC = CL["BTCUSDT"] if "BTCUSDT" in CL else CL.iloc[:, 0]
def flat(d):
    k = BTC.index.searchsorted(d, side="right") - 1
    if k < 31: return None
    c = BTC.iloc[k - 30:k + 1].to_numpy(); ch = c[-1] / c[0] - 1; path = np.abs(np.diff(np.log(c))).sum()
    return bool(abs(ch) < 0.08 or (path > 0 and abs(np.log(c[-1] / c[0])) / path < 0.15))
yr = lambda d: pd.Timestamp(int(d) * 86400, unit="s").year
FEE2 = 2 * (FEE + SLP)
def summ(nm, rows):
    X = pd.DataFrame(rows, columns=["d", "u", "fl"])
    if not len(X): pr(f"  {nm}: немає угод"); return
    for lab, z in (("BTC БОКОМ", X[X.fl == True]), ("BTC НЕ боком", X[X.fl == False])):
        if not len(z): continue
        e = z.sort_values("d").u.cumsum().to_numpy(); dd = (e - np.maximum.accumulate(e)).min(); ys = z.groupby(z.d.map(yr)).u.sum()
        a, b = z[z.d.map(yr) <= 2024].u.sum(), z[z.d.map(yr) >= 2025].u.sum()
        pr(f"  {nm} · {lab}: {len(z)} · ${z.u.mean():+.2f} на раз · у плюсі {100*(z.u > 0).mean():.0f}% · разом ${z.u.sum():+,.0f} · падіння ${dd:,.0f} · 2022–24 ${a:+,.0f} / 2025–26 ${b:+,.0f} · ".replace(",", " ")
           + " ".join(f"{y}:{v:+.0f}" for y, v in ys.items()))
days = CL.index[(CL.index >= int(pd.Timestamp("2022-02-01").timestamp() // 86400))]
RET = CL.pct_change(); VOL = RET.rolling(30).std()
res = []
for look in (7, 14, 30):
    for hold in (7, 14):
        for N in (3, 5, 8):
            for rk in ("ріст", "ріст/коливання"):
                for kind in ("сильні − слабкі", "лише сильні", "сильні − біткоїн"):
                    rows = []; d = days[0]; lastd = -99
                    while d + hold <= days[-1]:
                        if pd.Timestamp(int(d) * 86400, unit="s").day_of_week != 0 or d - lastd < hold or (d - look) not in CL.index or (d + hold) not in CL.index: d += 1; continue
                        if not flat(d): d += 1; continue
                        r0 = (CL.loc[d] / CL.loc[d - look] - 1).drop("BTCUSDT", errors="ignore").dropna()
                        if rk != "ріст": r0 = (r0 / VOL.loc[d].reindex(r0.index)).dropna()
                        if len(r0) < 20: d += 1; continue
                        fw = CL.loc[d + hold] / CL.loc[d] - 1; top, bot = r0.nlargest(N).index, r0.nsmallest(N).index
                        if kind == "сильні − слабкі": pnl = 400 * (fw[top].sum() - fw[bot].sum()) - 400 * 2 * N * FEE2
                        elif kind == "лише сильні": pnl = 400 * fw[top].sum() - 400 * N * FEE2
                        else: pnl = 400 * (fw[top].sum() - N * fw.get("BTCUSDT", 0)) - 400 * 2 * N * FEE2
                        ew = fw.drop("BTCUSDT", errors="ignore").reindex(r0.index).mean(); exc = 400 * N * (fw[top].mean() - ew) - 400 * N * FEE2      # контроль: краще за «усі монети порівну»?
                        if np.isfinite(pnl): rows.append((d, pnl, exc))
                        lastd = d; d += 1
                    if len(rows) < 15: continue
                    X = pd.DataFrame(rows, columns=["d", "u", "x"]); X["y"] = X.d.map(yr)
                    tr, te = X[X.y <= 2024], X[X.y >= 2025]; e = X.u.cumsum().to_numpy(); dd = (e - np.maximum.accumulate(e)).min()
                    ys = {y: g.u.sum() for y, g in X.groupby("y") if len(g) >= 8}
                    ok = len(te) >= 8 and te.u.sum() > 0 and all(v > 0 for v in ys.values()) and tr.x.sum() > 0 and te.x.sum() > 0
                    res.append((tr.u.mean() if len(tr) else -99, f"назад {look} дн · тримати {hold} дн · {N}+{N if kind != 'лише сильні' else 0} · {rk} · {kind}", len(X), X.u.sum(), dd, tr.u.sum(), te.u.sum(), len(te), ys, ok, tr.x.sum(), te.x.sum()))
res.sort(key=lambda x: -x[0])
pr(f"варіантів: {len(res)} · вибрано 8 найкращих на 2022–24 → перевірка 2025–26 (лише тижні, коли BTC іде боком; $ при $400 на монету)")
for m, nm, n, tot, dd, a, b, nb, ys, ok, xa, xb in res[:8]:
    pr(f"  {nm}: входів {n} · разом ${tot:+,.0f} · падіння ${dd:,.0f} · 2022–24 ${a:+,.0f} → 2025–26 ${b:+,.0f} ({nb}) · краще за «усі монети порівну»: 2022–24 ${xa:+,.0f} / 2025–26 ${xb:+,.0f} · ".replace(",", " ") + " ".join(f"{y}:{v:+.0f}" for y, v in ys.items()) + ("   <<< ПІДТВЕРДЖЕНО" if ok else ""))
pr("  для довідки — найгірші 3: " + " | ".join(f"{r[1]} ${r[3]:+.0f}" for r in res[-3:]))
