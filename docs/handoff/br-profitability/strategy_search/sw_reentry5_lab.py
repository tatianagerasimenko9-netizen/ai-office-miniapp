"""READ-ONLY. ПЕРЕЗАХІД v7 = v5 + ДЕНЬ ТИЖНЯ ВХОДУ (06.12.2026, власниця: «2–3 дні росту, а середа — сильний день СВІНГу: тоді й почнеться повернення»).
Записано ДО запуску. Відмінність від v5: вхід дозволено лише в день тижня D (день, що починається після денного закриття): «будь-який», «ср–пт», «пн–вт», «сб–нд».
Перший підхожий момент шукається окремо для кожного D (тобто «чекаємо середи»). Стопи S1/S2, цілі T1/T2; рівні f ∈ {0; 0,236; 0,382}.
(Далі — опис v5.)
ПЕРЕЗАХІД v5: ВХІД ПІСЛЯ N ЗЕЛЕНИХ ДНІВ ВІДСКОКУ (06.12.2026, власниця: «у нас було правило про кілька днів росту поспіль — використай»).
Записано ДО запуску. ГІПОТЕЗА. Джерело ідеї: журнал (розділ про дні росту поспіль): у 2022–26 після 2–3 днів росту частіше вниз (вгору 44–47%).
Угоди СВІНГу (як у v4), рух ≥3R / ≥5R; у вікні 30 днів шукаємо ПЕРШЕ денне закриття (UTC), коли:
  серія N ∈ {2, 3} денних закриттів проти напрямку СВІНГу поспіль (для SHORT — зелені), джерело серії: МОНЕТА або BTC; і відскок на закритті ≥ f ∈ {0; 0,236; 0,382; 0,5} імпульсу.
  БЕЗ СЕРІЇ (контроль ідеї): перше денне закриття з відскоком ≥ f.
  Вхід = денне закриття; СТОП: S1 вершина відскоку + 0,1 імпульсу; S2 рівень f + 0,5 імпульсу (від поточного екстремуму); ЦІЛЬ T1 повтор, T2 −0,25 імпульсу; до 45 днів.
Чесність як у v4: вибір лише на 2022–24 (топ-12), перевірка 2025–26; «ПІДТВЕРДЖЕНО» = 2025–26 плюс (n ≥ 15), кожен рік з n ≥ 10 плюс, краще за навмання, t ≥ 3,5.
Використання: sw_reentry5_lab.py swmfe_trades.csv"""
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

RNG = np.random.default_rng(19); T = []; busy = {}; NH = 270
BT = dict(zip(*[(B4["BTCUSDT"][0] // 86400).astype(int), B4["BTCUSDT"][3]])); BTd = pd.Series(BT).sort_index()
BTup = (BTd.diff() > 0).astype(int); BTdn = (BTd.diff() < 0).astype(int)
def streak(sr): return sr.groupby((sr != sr.shift()).cumsum()).cumsum() * sr
BSU, BSD = streak(BTup), streak(BTdn)
for r in SW.itertuples():
    if r.sym not in B4: continue
    t4, H, L, C = B4[r.sym]; i = int(np.searchsorted(t4, r.ts))
    if i >= len(C) - 10 or abs(t4[i] - r.ts) > 1 or busy.get(r.sym, -1) >= i: continue
    sd = int(r.side); e = C[i]; R = e * r.risk_pct; sl0 = e - sd * R; tp0 = e + sd * TPR * R
    end = min(len(C) - 1, i + HOLD)
    for j in range(i + 1, min(len(C), i + 1 + HOLD)):
        if ((L[j] <= sl0) if sd > 0 else (H[j] >= sl0)) or ((H[j] >= tp0) if sd > 0 else (L[j] <= tp0)): end = j; break
    busy[r.sym] = end
    # денні закриття монети: бар, що закінчує день UTC (початок 20:00)
    dayend = (t4 % 86400) == 72000
    for K in (3, 5):
        m = e; jk = None
        for j in range(i + 1, end + 1):
            m = max(m, H[j]) if sd > 0 else min(m, L[j])
            if sd * (m - e) / R >= K: jk = j; break
        if jk is None: continue
        W1 = min(len(C), jk + 1 + 180); rg = regime(t4[jk])
        mm = m; peak = None; dcl = []; done = set()
        for j in range(jk + 1, W1):
            if (H[j] > mm) if sd > 0 else (L[j] < mm): mm = max(mm, H[j]) if sd > 0 else min(mm, L[j]); peak = None
            adv = L[j] if sd > 0 else H[j]; peak = adv if peak is None else (min(peak, adv) if sd > 0 else max(peak, adv))
            if not dayend[j]: continue
            dcl.append(C[j]); imp = abs(e - mm); retr = sd * (mm - C[j]) / imp if imp > 0 else 0
            cs = 0
            for k in range(len(dcl) - 1, 0, -1):
                if (dcl[k] < dcl[k - 1]) if sd > 0 else (dcl[k] > dcl[k - 1]): cs += 1
                else: break
            dd = int(t4[j] // 86400); bs = int((BSD if sd > 0 else BSU).get(dd, 0))
            wd = time.gmtime(t4[j] + 14400).tm_wday
            for f in (0.0, 0.236, 0.382):
                if retr < f: continue
                for src, N in (("без серії", 0), ("монета 2 дні", 2), ("монета 3 дні", 3), ("BTC 2 дні", 2), ("BTC 3 дні", 3)):
                  for dn, dset in (("будь-який день", (0, 1, 2, 3, 4, 5, 6)), ("вхід ср–пт", (2, 3, 4)), ("вхід пн–вт", (0, 1)), ("вхід сб–нд", (5, 6))):
                    if wd not in dset: continue
                    key = (f, src, dn)
                    if key in done: continue
                    have = (cs if src.startswith("монета") else bs) if N else 0
                    if N and have < N: continue
                    done.add(key); ent = C[j]
                    for sn, slv in (("S1 вершина+0,1", peak - sd * 0.1 * imp), ("S2 f+0,5", mm - sd * (max(f, retr) + 0.5) * imp)):
                        for tn, tpv in (("T1", mm), ("T2", mm + sd * 0.25 * imp)):
                            rp = abs(ent - slv) / ent
                            if rp < 0.003 or sd * (ent - slv) <= 0 or sd * (tpv - ent) <= 0: continue
                            Rv, how = walk(H, L, C, j + 1, NH, sd, ent, slv, tpv)
                            jr = int(RNG.integers(jk + 1, W1)); ec = C[jr]; Rc, hc = walk(H, L, C, jr + 1, NH, sd, ec, ec * (1 - sd * rp), ec * (tpv / ent))
                            T.append((r.sym, r.y, sd, K, f"{dn} · {src} · відскок≥{f} · {sn} · {tn}", 10 * (Rv - cost(how, rp)), 10 * (Rc - cost(hc, rp)), rg))
X = pd.DataFrame(T, columns=["s", "y", "sd", "K", "tag", "u", "uc", "rg"])
pr(f"ВАРІАНТИ: {X.groupby(['sd','K','tag']).ngroups} · угод-варіантів {len(X)}")
pr("\nДЕНЬ ТИЖНЯ ВХОДУ (≥3R · стоп S1 вершина+0,1 · ціль T1): $/угоду, виграшних, 2022–24 / 2025–26")
for sd, nm in ((-1, "SHORT"), (1, "LONG")):
    for f in (0.0, 0.236, 0.382):
        for src in ("без серії", "BTC 2 дні", "BTC 3 дні", "монета 2 дні"):
            row = []
            for dn in ("будь-який день", "вхід ср–пт", "вхід пн–вт", "вхід сб–нд"):
                z = X[(X.sd == sd) & (X.K == 3) & (X.tag == f"{dn} · {src} · відскок≥{f} · S1 вершина+0,1 · T1")]
                row.append(f"{dn}: ${z.u.mean():+.2f} ({len(z)}, {100*(z.u > 0).mean():.0f}%; ${z[z.y <= 2024].u.mean():+.2f} / ${z[z.y >= 2025].u.mean():+.2f})")
            pr(f"  {nm} · {src} · відскок≥{f}: " + " | ".join(row))
for sd, nm in ((-1, "SHORT"), (1, "LONG")):
    for rgf, rgn in ((None, "усі режими"), (sd, "режим за напрямком")):
        Z = X[X.sd == sd] if rgf is None else X[(X.sd == sd) & (X.rg == rgf)]
        tr = Z[Z.y <= 2024]; g = tr.groupby(["K", "tag"]).u.agg(["mean", "count"]); g = g[g["count"] >= 30].sort_values("mean", ascending=False).head(12)
        pr(f"\n{nm} · {rgn} — топ-12 вибрано на 2022–24, перевірка на 2025–26:")
        for (K, tag), row in g.iterrows():
            z = Z[(Z.K == K) & (Z.tag == tag)]; te = z[z.y >= 2025]
            ys = [y for y in sorted(z.y.unique()) if (z.y == y).sum() >= 10]; by = [z[z.y == y].u.mean() for y in ys]
            tt = z.u.mean() / (z.u.std() + 1e-9) * np.sqrt(len(z)); ok = len(te) >= 15 and te.u.mean() > 0 and all(v > 0 for v in by) and z.u.mean() > z.uc.mean() and tt >= 3.5
            big = z[z.s.isin(["BTCUSDT", "ETHUSDT", "SOLUSDT"])]
            pr(f"  ≥{K}R · {tag}: навчання ${row['mean']:+.2f} ({int(row['count'])}) → ПЕРЕВІРКА 2025–26 ${te.u.mean():+.2f} ({len(te)}, виграшних {100*(te.u > 0).mean():.0f}%) · усього ${z.u.mean():+.2f}/угоду, разом ${z.u.sum():+.0f}, виграшних {100*(z.u > 0).mean():.0f}% · t={tt:.1f}"
               f" · навмання ${z.uc.mean():+.2f} · BTC/ETH/SOL ${big.u.mean():+.2f} ({len(big)}) · " + " ".join(f"{y}:{v:+.2f}({(z.y == y).sum()})" for y, v in zip(ys, by)) + ("   <<< ПІДТВЕРДЖЕНО" if ok else ""))
