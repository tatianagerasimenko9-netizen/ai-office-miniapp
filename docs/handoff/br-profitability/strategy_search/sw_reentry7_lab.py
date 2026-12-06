"""READ-ONLY. ПЕРЕЗАХІД v9: ТРИ РЕЖИМИ РИНКУ (бик / ведмідь / боковик) І ДЕНЬ ТИЖНЯ (06.12.2026, власниця: «2022–24 мінус — можливо, це боковик; перевір спочатку;
якщо п'ятниця найгірша — не давати сигнали в п'ятницю; а для LONG п'ятниця яка?»). Записано ДО запуску. ГІПОТЕЗА.
РЕЖИМ BTC на день входу (учорашнє денне закриття): БОКОВИК = правило Офісу btc_flat30 (|зміна за 30 дн| < 8% або прямота < 0,15, журнал DH);
  інакше БИК = BTC вище 200-денної, ВЕДМІДЬ = нижче. (Те саме правило, що вже працює для перевернутого СВІНГу.)
А) ПОВТОР точно за правилом office_td/repeat.py: ≥K R (K = 5 — як у живому; K = 3 — більше угод для розрізу), рівень 0,618, повернення ≤ 3 дн, стоп Z + 0,25, ціль пів шляху; SHORT і LONG-дзеркало.
Б) «Вхід на першому денному закритті після дна» (v8): k = 1…5 день, стоп за вершиною відскоку + 0,1, ціль пів шляху (T0) і повтор дна (T1).
Розріз: режим × день тижня входу; по роках; окремо 2022–24 / 2025–26. Без вибору варіантів — лише ці правила.
Використання: sw_reentry7_lab.py swmfe_trades.csv"""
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

_bc = pd.Series(_bc, index=(_bt // 86400).astype(int)).groupby(level=0).last()
def regime3(ts):
    d = int(ts // 86400) - 1; k = _bc.index.searchsorted(d, side="right") - 1
    if k < 200: return "—"
    c = _bc.iloc[k - 30:k + 1].to_numpy(); ch = c[-1] / c[0] - 1; path = np.abs(np.diff(np.log(c))).sum()
    if abs(ch) < 0.08 or (path > 0 and abs(np.log(c[-1] / c[0])) / path < 0.15): return "боковик"
    return "бик" if _bc.iloc[k] > _bc.iloc[k - 199:k + 1].mean() else "ведмідь"
WD = ["пн", "вт", "ср", "чт", "пт", "сб", "нд"]
T = []; busy = {}; NH = 360
for r in SW.itertuples():
    if r.sym not in B4: continue
    t4, H, L, C = B4[r.sym]; i = int(np.searchsorted(t4, r.ts))
    if i >= len(C) - 10 or abs(t4[i] - r.ts) > 1 or busy.get(r.sym, -1) >= i: continue
    sd = int(r.side); e = C[i]; R = e * r.risk_pct; sl0 = e - sd * R; tp0 = e + sd * TPR * R
    end = min(len(C) - 1, i + HOLD)
    for j in range(i + 1, min(len(C), i + 1 + HOLD)):
        if ((L[j] <= sl0) if sd > 0 else (H[j] >= sl0)) or ((H[j] >= tp0) if sd > 0 else (L[j] <= tp0)): end = j; break
    busy[r.sym] = end
    for K in (3, 5):
        m = e; jk = None
        for j in range(i + 1, end + 1):
            m = max(m, H[j]) if sd > 0 else min(m, L[j])
            if sd * (m - e) / R >= K: jk = j; break
        if jk is None: continue
        jm, mm = jk, m
        for j in range(jk + 1, end + 1):
            if (H[j] > mm) if sd > 0 else (L[j] < mm): mm, jm = (H[j] if sd > 0 else L[j]), j
        imp = abs(e - mm); W1 = min(len(C), jm + 1 + 360)
        def add(kind, je, ent, slv, tpv):
            rp = abs(ent - slv) / ent
            if rp < 0.003 or sd * (ent - slv) <= 0 or sd * (tpv - ent) <= 0: return
            Rv, how = walk(H, L, C, je + 1, NH, sd, ent, slv, tpv)
            T.append((r.sym, r.y, sd, K, kind, 10 * (Rv - cost(how, rp)), regime3(t4[je] + 14400), WD[time.gmtime(t4[je] + 14400).tm_wday]))
        # А) ПОВТОР
        Z = mm - sd * 0.618 * imp; jb = None
        for j in range(jm + 1, W1):
            if (H[j] > mm) if sd > 0 else (L[j] < mm): break
            if (C[j] < Z) if sd > 0 else (C[j] > Z): jb = j; break
        if jb is not None:
            for q in range(jb + 1, min(W1, jb + 19)):
                if (C[q] > Z) if sd > 0 else (C[q] < Z):
                    add("ПОВТОР", q, C[q], Z - sd * 0.25 * imp, (C[q] + mm) / 2); break
        # Б) перше денне закриття після дна (k = 1…5)
        if K == 3:
            pk = mm; dm = int(t4[jm] // 86400)
            for j in range(jm + 1, W1):
                if (H[j] > mm) if sd > 0 else (L[j] < mm): break
                adv = L[j] if sd > 0 else H[j]; pk = (min(pk, adv) if sd > 0 else max(pk, adv))
                if (t4[j] % 86400) != 72000: continue
                k = int(t4[j] // 86400) - dm
                if k < 1 or k > 5: continue
                add("ДЕННИЙ T0", j, C[j], pk - sd * 0.1 * imp, (C[j] + mm) / 2); add("ДЕННИЙ T1", j, C[j], pk - sd * 0.1 * imp, mm)
X = pd.DataFrame(T, columns=["s", "y", "sd", "K", "kind", "u", "rg", "wd"])
f = lambda z: f"${z.u.mean():+.2f} ({len(z)}, {100*(z.u > 0).mean():.0f}%)" if len(z) else "—"
pr("ДЕ ЯКІ РОКИ: частка днів входу за режимом (SHORT ПОВТОР ≥3R) — щоб побачити, чи 2022–24 = боковик")
for y in sorted(X.y.unique()):
    z = X[(X.y == y) & (X.kind == "ДЕННИЙ T0")]; pr(f"  {y}: " + " · ".join(f"{rg} {100*(z.rg == rg).mean():.0f}%" for rg in ("бик", "ведмідь", "боковик")) + f" (входів {len(z)})")
for sd, nm in ((-1, "SHORT"), (1, "LONG")):
    for kind, K in (("ПОВТОР", 5), ("ПОВТОР", 3), ("ДЕННИЙ T0", 3), ("ДЕННИЙ T1", 3)):
        Z = X[(X.sd == sd) & (X.kind == kind) & (X.K == K)]
        if len(Z) < 10: continue
        pr(f"\n{nm} · {kind} · рух ≥{K}R: усього {f(Z)} · 2022–24 {f(Z[Z.y <= 2024])} · 2025–26 {f(Z[Z.y >= 2025])}")
        for rg in ("бик", "ведмідь", "боковик"):
            z = Z[Z.rg == rg]; pr(f"   режим {rg}: {f(z)} · 2022–24 {f(z[z.y <= 2024])} · 2025–26 {f(z[z.y >= 2025])} · по роках " + " ".join(f"{y}:{z[z.y == y].u.mean():+.2f}({(z.y == y).sum()})" for y in sorted(z.y.unique())))
        pr("   день тижня входу: " + " | ".join(f"{w} {f(Z[Z.wd == w])}" for w in WD))
        pr("   день тижня, 2022–24: " + " | ".join(f"{w} ${Z[(Z.wd == w) & (Z.y <= 2024)].u.mean():+.2f}" for w in WD))
        pr("   день тижня, 2025–26: " + " | ".join(f"{w} ${Z[(Z.wd == w) & (Z.y >= 2025)].u.mean():+.2f}" for w in WD))
        z = Z[Z.wd != "пт"]; pr(f"   БЕЗ П'ЯТНИЦІ: {f(z)} · 2022–24 {f(z[z.y <= 2024])} · 2025–26 {f(z[z.y >= 2025])}")
        for rg in ("бик", "ведмідь", "боковик"):
            zz = Z[Z.rg == rg]
            if len(zz) >= 30: pr(f"   {rg} × день: " + " | ".join(f"{w} {f(zz[zz.wd == w])}" for w in WD))
