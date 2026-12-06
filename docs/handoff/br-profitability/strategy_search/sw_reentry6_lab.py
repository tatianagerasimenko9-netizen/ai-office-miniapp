"""READ-ONLY. ПЕРЕЗАХІД v8: ВІДСКОК ПОЧАВСЯ НА ВИХІДНИХ? ВХІД НА 1-4 ДЕНЬ ВІДСКОКУ (06.12.2026, власниця: «відскок почався на вихідних: сб — 1-й день, пн — 2-й, вт — 3-й;
ріст тримається ~3 дні, тому пн–вт такий сильний — перевір»). Записано ДО запуску. ГІПОТЕЗА.
Угоди СВІНГу, рух ≥3R; ДНО = найкраща ціна в межах угоди СВІНГу (день дна = початок відскоку). Вхід на денному закритті k-го дня ПІСЛЯ дня дна (k = 1…5),
якщо дно ще не оновлено; стоп — вершина відскоку + 0,1 імпульсу; ціль — повтор дна (T1) або пів шляху (T0); до 45 днів; ризик $10.
Розріз: день тижня ДНА (вихідні сб–нд / будні), день тижня ВХОДУ; 2022–24 / 2025–26; SHORT і LONG. Також: на який день відскоку припадає його вершина (розподіл).
Використання: sw_reentry6_lab.py swmfe_trades.csv"""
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

T = []; PK = []; busy = {}; NH = 270
for r in SW.itertuples():
    if r.sym not in B4: continue
    t4, H, L, C = B4[r.sym]; i = int(np.searchsorted(t4, r.ts))
    if i >= len(C) - 10 or abs(t4[i] - r.ts) > 1 or busy.get(r.sym, -1) >= i: continue
    sd = int(r.side); e = C[i]; R = e * r.risk_pct; sl0 = e - sd * R; tp0 = e + sd * TPR * R
    end = min(len(C) - 1, i + HOLD)
    for j in range(i + 1, min(len(C), i + 1 + HOLD)):
        if ((L[j] <= sl0) if sd > 0 else (H[j] >= sl0)) or ((H[j] >= tp0) if sd > 0 else (L[j] <= tp0)): end = j; break
    busy[r.sym] = end
    m = e; jk = None
    for j in range(i + 1, end + 1):
        m = max(m, H[j]) if sd > 0 else min(m, L[j])
        if sd * (m - e) / R >= 3: jk = j; break
    if jk is None: continue
    jm = jk; mm = m
    for j in range(jk + 1, end + 1):
        if (H[j] > mm) if sd > 0 else (L[j] < mm): mm, jm = (H[j] if sd > 0 else L[j]), j
    imp = abs(e - mm); rg = regime(t4[jm]); dm = int(t4[jm] // 86400); wdm = time.gmtime(dm * 86400).tm_wday
    # вершина відскоку до оновлення дна (у межах 30 днів)
    peak = mm; dpk = 0; W1 = min(len(C), jm + 1 + 180)
    for j in range(jm + 1, W1):
        if (H[j] > mm) if sd > 0 else (L[j] < mm): break
        adv = L[j] if sd > 0 else H[j]
        if (adv < peak) if sd > 0 else (adv > peak): peak = adv; dpk = int(t4[j] // 86400) - dm
    PK.append((sd, r.y, wdm, dpk))
    pk = mm; renewed = False
    for j in range(jm + 1, W1):
        if (H[j] > mm) if sd > 0 else (L[j] < mm): renewed = True; break
        adv = L[j] if sd > 0 else H[j]; pk = (min(pk, adv) if sd > 0 else max(pk, adv))
        if (t4[j] % 86400) != 72000: continue
        k = int(t4[j] // 86400) - dm
        if k < 1 or k > 5: continue
        ent = C[j]; slv = pk - sd * 0.1 * imp
        for tn, tpv in (("T1 повтор дна", mm), ("T0 пів шляху", (ent + mm) / 2)):
            rp = abs(ent - slv) / ent
            if rp < 0.003 or sd * (ent - slv) <= 0 or sd * (tpv - ent) <= 0: continue
            Rv, how = walk(H, L, C, j + 1, NH, sd, ent, slv, tpv)
            T.append((r.sym, r.y, sd, k, wdm, time.gmtime(t4[j] + 14400).tm_wday, tn, 10 * (Rv - cost(how, rp)), rg))
X = pd.DataFrame(T, columns=["s", "y", "sd", "k", "wdm", "wde", "tn", "u", "rg"]); P = pd.DataFrame(PK, columns=["sd", "y", "wdm", "dpk"])
WD = ["пн", "вт", "ср", "чт", "пт", "сб", "нд"]; f = lambda z: f"${z.u.mean():+.2f} ({len(z)}, {100*(z.u > 0).mean():.0f}%; 22–24 ${z[z.y <= 2024].u.mean():+.2f} / 25–26 ${z[z.y >= 2025].u.mean():+.2f})" if len(z) else "—"
pr("НА ЯКИЙ ДЕНЬ ВІДСКОКУ ПРИПАДАЄ ЙОГО ВЕРШИНА (днів від дня дна; до оновлення дна, вікно 30 днів)")
for sd, nm in ((-1, "SHORT (відскок угору)"), (1, "LONG (відкат униз)")):
    z = P[P.sd == sd]; pr(f"  {nm}: {len(z)} · вершина в день 0: {100*(z.dpk == 0).mean():.0f}% · 1: {100*(z.dpk == 1).mean():.0f}% · 2: {100*(z.dpk == 2).mean():.0f}% · 3: {100*(z.dpk == 3).mean():.0f}% · 4–7: {100*z.dpk.between(4, 7).mean():.0f}% · 8+: {100*(z.dpk >= 8).mean():.0f}% · медіана {z.dpk.median():.0f}")
    for nmw, ws in (("дно на вихідних (сб–нд)", (5, 6)), ("дно в будні", (0, 1, 2, 3, 4))):
        zz = z[z.wdm.isin(ws)]; pr(f"      {nmw}: {len(zz)} · вершина в день 1–3: {100*zz.dpk.between(1, 3).mean():.0f}% · медіана {zz.dpk.median():.0f} дн")
for sd, nm in ((-1, "SHORT"), (1, "LONG")):
    for tn in ("T1 повтор дна", "T0 пів шляху"):
        pr(f"\n{nm} · {tn} — вхід на k-й день після дня дна (стоп за вершиною відскоку):")
        for k in range(1, 6):
            z = X[(X.sd == sd) & (X.tn == tn) & (X.k == k)]
            pr(f"  день {k}: усі {f(z)} · дно на вихідних {f(z[z.wdm.isin((5, 6))])} · дно в будні {f(z[~z.wdm.isin((5, 6))])}")
        pr(f"  за днем тижня ВХОДУ (усі k):")
        for w in range(7):
            z = X[(X.sd == sd) & (X.tn == tn) & (X.wde == w)]; pr(f"    вхід {WD[w]}: {f(z)}")
        z = X[(X.sd == sd) & (X.tn == tn) & X.wdm.isin((5, 6)) & (X.k == 3)]
        pr(f"  ВАША ГІПОТЕЗА (дно сб–нд, вхід на 3-й день): {f(z)} · по роках " + " ".join(f"{y}:{z[z.y == y].u.mean():+.2f}({(z.y == y).sum()})" for y in sorted(z.y.unique())))
