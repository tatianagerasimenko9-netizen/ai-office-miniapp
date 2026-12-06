"""READ-ONLY. ПЕРЕЗАХІД v6: «ВИБИЛИ СТОП — ПОВЕРНУЛИСЬ — ПОЇХАЛИ ОНОВЛЮВАТИ» + ЧАС ДО ОНОВЛЕННЯ (06.12.2026, ідея власниці). Записано ДО запуску. ГІПОТЕЗА; «хибний пробій» — ЗОВНІШНЄ.
Угоди СВІНГу (як у v4), рух ≥3R / ≥5R, далі вікно 60 днів.
ЧАСТИНА А. ЧАС: скільки днів від найкращої ціни (дна для SHORT) до її оновлення; частка оновлених за 3 / 7 / 14 / 30 / 60 / 90 днів; окремо за глибиною відскоку до оновлення
  (< 0,5; 0,5–1,0 = до старого входу; 1,0–стоп СВІНГу; вище стопу СВІНГу); також скільки днів від вершини відскоку до оновлення. SHORT і LONG.
ЧАСТИНА Б. ВХІД ПІСЛЯ ХИБНОГО ПРОБОЮ: рівень Z ∈ {0,618 відскоку; старий вхід СВІНГУ (1,0); старий стоп СВІНГУ; 1,272}. Подія: 4-год закриття за Z (для SHORT — вище),
  потім перше 4-год закриття назад за Z протягом D ∈ {3, 7} днів → вхід за закриттям. СТОП: S1 вершина викиду + 0,1 імпульсу; S2 Z + 0,25 імпульсу. ЦІЛЬ: T1 повтор дна; T0 половина шляху до дна; до 60 днів.
  Чесність: вибір лише на 2022–24 (топ-12), перевірка 2025–26; «ПІДТВЕРДЖЕНО» = 2025–26 плюс (n ≥ 15), плюс кожен рік з n ≥ 10, краще за навмання, t ≥ 3,5.
Використання: sw_reentry4_lab.py swmfe_trades.csv"""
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

RNG = np.random.default_rng(17); T = []; A = []; busy = {}; NH = 360; WIN = 360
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
        # найкраща ціна в межах угоди СВІНГу після K R
        jm = jk; mm = m
        for j in range(jk + 1, end + 1):
            if (H[j] > mm) if sd > 0 else (L[j] < mm): mm, jm = (H[j] if sd > 0 else L[j]), j
        imp = abs(e - mm); W1 = min(len(C), jm + 1 + WIN); rg = regime(t4[jm])
        # ЧАСТИНА А
        peak = mm; jp = jm; jr_ = None
        for j in range(jm + 1, W1):
            if (H[j] > mm) if sd > 0 else (L[j] < mm): jr_ = j; break
            adv = L[j] if sd > 0 else H[j]
            if (adv < peak) if sd > 0 else (adv > peak): peak, jp = adv, j
        depth = sd * (mm - peak) / imp if imp > 0 else 0; stopd = (abs(sl0 - mm) / imp) if imp > 0 else 9
        A.append((r.sym, r.y, sd, K, rg, depth, stopd, (jr_ - jm) / 6 if jr_ else np.nan, (jr_ - jp) / 6 if jr_ else np.nan))
        # ЧАСТИНА Б
        for zn, zf in (("0,618", 0.618), ("старий вхід", 1.0), ("старий стоп", stopd), ("1,272", 1.272)):
            Z = mm - sd * zf * imp
            for D in (3, 7):
                jb = None
                for j in range(jm + 1, W1):
                    if (H[j] > mm) if sd > 0 else (L[j] < mm): break          # дно вже оновлено — сценарій скасовано
                    if (C[j] < Z) if sd > 0 else (C[j] > Z): jb = j; break
                if jb is None: continue
                je = None; ex = L[jb] if sd > 0 else H[jb]
                for q in range(jb + 1, min(W1, jb + 1 + 6 * D)):
                    ex = min(ex, L[q]) if sd > 0 else max(ex, H[q])
                    if (C[q] > Z) if sd > 0 else (C[q] < Z): je = q; break
                if je is None: continue
                ent = C[je]
                for sn, slv in (("S1 за викидом", ex - sd * 0.1 * imp), ("S2 Z+0,25", Z - sd * 0.25 * imp)):
                    for tn, tpv in (("T1 повтор дна", mm), ("T0 пів шляху", (ent + mm) / 2)):
                        rp = abs(ent - slv) / ent
                        if rp < 0.003 or sd * (ent - slv) <= 0 or sd * (tpv - ent) <= 0: continue
                        Rv, how = walk(H, L, C, je + 1, NH, sd, ent, slv, tpv)
                        jr = int(RNG.integers(jm + 1, W1)); ec = C[jr]; Rc, hc = walk(H, L, C, jr + 1, NH, sd, ec, ec * (1 - sd * rp), ec * (tpv / ent))
                        T.append((r.sym, r.y, sd, K, f"рівень {zn} · повернення ≤{D} дн · {sn} · {tn}", 10 * (Rv - cost(how, rp)), 10 * (Rc - cost(hc, rp)), rg, (je - jm) / 6))
Q = pd.DataFrame(A, columns=["s", "y", "sd", "K", "rg", "depth", "stopd", "dren", "dpk"])
pr("ЧАСТИНА А. ЧАС ДО ОНОВЛЕННЯ найкращої ціни після руху СВІНГу (вікно 60 днів)")
for sd, nm in ((-1, "SHORT (оновити дно)"), (1, "LONG (оновити вершину)")):
    for K in (3, 5):
        z = Q[(Q.sd == sd) & (Q.K == K)]
        if len(z) < 20: continue
        ok = z.dren.notna()
        pr(f"  {nm}, рух ≥{K}R: {len(z)} випадків · оновили за 3 дн {100*(z.dren <= 3).mean():.0f}% · 7 дн {100*(z.dren <= 7).mean():.0f}% · 14 дн {100*(z.dren <= 14).mean():.0f}% · 30 дн {100*(z.dren <= 30).mean():.0f}% · 60 дн {100*ok.mean():.0f}%"
           f" · серед оновлених: медіана {z.dren.median():.1f} дн (від вершини відскоку {z.dpk.median():.1f} дн), 3 з 4 за ≤{z.dren.quantile(.75):.0f} дн")
        for lo, hi, nmb in ((0, 0.5, "відскок <0,5"), (0.5, 1.0, "0,5–старий вхід"), (1.0, 99, "вище старого входу")):
            zz = z[(z.depth >= lo) & (z.depth < hi)]
            if len(zz) < 10: continue
            pr(f"      {nmb}: {len(zz)} · оновили за 60 дн {100*zz.dren.notna().mean():.0f}% · медіана {zz.dren.median():.1f} дн від дна, {zz.dpk.median():.1f} дн від вершини відскоку")
        zz = z[z.depth >= z.stopd]
        if len(zz) >= 10: pr(f"      вище старого СТОПУ СВІНГу: {len(zz)} ({100*len(zz)/len(z):.0f}%) · оновили за 60 дн {100*zz.dren.notna().mean():.0f}% · медіана {zz.dren.median():.1f} дн від дна, {zz.dpk.median():.1f} дн від вершини")
        for rg, rn in ((-1, "BTC нижче 200-денної"), (1, "BTC вище 200-денної")):
            zz = z[z.rg == rg]
            if len(zz) >= 10: pr(f"      {rn}: {len(zz)} · оновили за 30 дн {100*(zz.dren <= 30).mean():.0f}%, за 60 дн {100*zz.dren.notna().mean():.0f}% · медіана {zz.dren.median():.1f} дн")
X = pd.DataFrame(T, columns=["s", "y", "sd", "K", "tag", "u", "uc", "rg", "dd"])
pr(f"\nЧАСТИНА Б. ВХІД ПІСЛЯ ХИБНОГО ПРОБОЮ · варіантів {X.groupby(['sd','K','tag']).ngroups} · угод-варіантів {len(X)}")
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
               f" · навмання ${z.uc.mean():+.2f} · вхід через {z.dd.median():.0f} дн від дна · BTC/ETH/SOL ${big.u.mean():+.2f} ({len(big)}) · " + " ".join(f"{y}:{v:+.2f}({(z.y == y).sum()})" for y, v in zip(ys, by)) + ("   <<< ПІДТВЕРДЖЕНО" if ok else ""))
