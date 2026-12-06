"""READ-ONLY. ПЕРЕЗАХІД v4: ЧОМУ SHORT-перезахід програє і як це розв'язати (06.12.2026, власниця: «ідея правильна, шукай закономірність далі»). Записано ДО запуску. ГІПОТЕЗА.
ДІАГНОЗ v1–v3: відскок до оновлення мінімуму — медіана 0,67 імпульсу, у 3 з 4 ≤ 1,16 (часто ВИЩЕ входу СВІНГу) → стоп 0,786 вибиває; ведмежі ралі (2022) особливо великі.
ПЕРЕВІРЯЄМО (і SHORT, і LONG дзеркально; імпульс ≥3R і ≥5R; вікно 30 днів від K R; тримати до 45 днів; витрати як раніше; ризик $10):
  ВХІД: A — лімітом на рівні f ∈ {0,618; 0,786; 1,0 (вхід СВІНГу); 1,272}; C — торкнулись f, потім 4-год закриття нижче мінімуму останньої доби (6 свічок) за ≤5 днів;
        R — торкнулись f і RSI(14, 4 год) був ≥65 (LONG ≤35), потім закриття RSI <55 (LONG >45) за ≤7 днів.
  СТОП: +0,25 або +0,5 імпульсу за рівнем f; для C/R ще «вершина відскоку + 0,1 імпульсу». ЦІЛЬ: T1 повтор мінімуму; T2 на 0,25 імпульсу нижче.
  SC — ДРОБОВИЙ ВХІД: три лімітні ордери по $3,33 ризику на 0,618 / 0,786 / 1,0, спільний стоп 1,272, ціль — повтор мінімуму.
ПЕРЕВІРКА ЧЕСНОСТІ: варіанти вибираємо ЛИШЕ на 2022–24 (топ-12 за $/угоду, n ≥ 30), потім дивимось 2025–26 (не бачили при виборі) + по роках + навмання + режим BTC.
  «ПІДТВЕРДЖЕНО» = 2025–26 плюс (n ≥ 15), плюс у кожному році з n ≥ 10, краще за навмання, і t ≥ 3,5 по всіх угодах (на штучних випадкових даних найкращий t = 3,1 — поріг вище за нього). Виправлено до запуску: дробовий вхід рахує всі заповнені частини; лімітний вхід не бере ціль на барі заповнення.
Використання: sw_reentry2_lab.py swmfe_trades.csv"""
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


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.clip(d, 0, None)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.clip(-d, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).fillna(50).to_numpy()
RS = {s: rsi(v[3]) for s, v in B4.items()}
def wfill(H, L, C, jf, n, sd, e, sl, tp):
    if (L[jf] <= sl) if sd > 0 else (H[jf] >= sl): return -1.0, "sl"
    return walk(H, L, C, jf + 1, n, sd, e, sl, tp)
RNG = np.random.default_rng(11); T = []; P1 = []; busy = {}; NH = 270
for r in SW.itertuples():
    if r.sym not in B4: continue
    t4, H, L, C = B4[r.sym]; RI = RS[r.sym]; i = int(np.searchsorted(t4, r.ts))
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
        rg = regime(t4[jk]); W1 = min(len(C), jk + 1 + 180)
        # стан на кожному барі: поточний екстремум mm, імпульс imp, глибина відскоку retr
        mm = m; st = []
        for j in range(jk + 1, W1):
            if (H[j] > mm) if sd > 0 else (L[j] < mm): mm = max(mm, H[j]) if sd > 0 else min(mm, L[j])
            imp = abs(e - mm); adv = L[j] if sd > 0 else H[j]; st.append((j, mm, imp, sd * (mm - adv) / imp if imp > 0 else 0))
        if K == 3:
            mx = max((x[3] for x in st), default=0); P1.append((r.sym, r.y, sd, rg, mx))
        def add(tag, je, ent, slv, tpv, mmv, extra=0):
            rp = abs(ent - slv) / ent
            if rp < 0.003 or sd * (ent - slv) <= 0 or sd * (tpv - ent) <= 0: return
            Rv, how = (wfill if extra else walk)(H, L, C, je, NH, sd, ent, slv, tpv)
            jr = int(RNG.integers(jk + 1, W1)); ec = C[jr]; Rc, hc = walk(H, L, C, jr + 1, NH, sd, ec, ec * (1 - sd * rp), ec * (tpv / ent))
            T.append((r.sym, r.y, sd, K, tag, 10 * (Rv - cost(how, rp)), 10 * (Rc - cost(hc, rp)), rg))
        for f in (0.618, 0.786, 1.0, 1.272):
            hit = next((k for k, x in enumerate(st) if x[3] >= f), None)
            if hit is None: continue
            j, mmv, imp, _ = st[hit]; lvl = mmv - sd * f * imp
            for tn, tpv in (("T1", mmv), ("T2", mmv + sd * 0.25 * imp)):
                for x in (0.25, 0.5):
                    add(f"A f{f} стоп+{x} {tn}", j, lvl, mmv - sd * (f + x) * imp, tpv, mmv, extra=1)
                # підтвердження
                for mode in ("C", "R"):
                    je = None; peak = max(H[j], H[j]) if sd < 0 else min(L[j], L[j]); hot = (RI[j] >= 65) if sd < 0 else (RI[j] <= 35)
                    for q in range(j + 1, min(W1, j + 1 + (30 if mode == "C" else 42))):
                        peak = max(peak, H[q]) if sd < 0 else min(peak, L[q])
                        if mode == "C":
                            ref = L[q - 6:q].min() if sd < 0 else H[q - 6:q].max()
                            if (C[q] < ref) if sd < 0 else (C[q] > ref): je = q; break
                        else:
                            hot = hot or ((RI[q] >= 65) if sd < 0 else (RI[q] <= 35))
                            if hot and ((RI[q] < 55) if sd < 0 else (RI[q] > 45)): je = q; break
                    if je is None: continue
                    ent = C[je]
                    for sn, slv in (("стоп+0.25", mmv - sd * (f + 0.25) * imp), ("стоп+0.5", mmv - sd * (f + 0.5) * imp), ("стоп за вершиною", peak - sd * 0.1 * imp)):
                        add(f"{mode} f{f} {sn} {tn}", je + 1, ent, slv, tpv, mmv)
        # дробовий вхід
        k0 = next((k for k, x in enumerate(st) if x[3] >= 0.618), None)
        if k0 is not None:
            j0, mmv, imp, _ = st[k0]; stp = mmv - sd * 1.272 * imp; tot = 0.0; ok = False; ctl = 0.0
            for f in (0.618, 0.786, 1.0):
                ent = mmv - sd * f * imp; jf = next((st[k][0] for k in range(k0, len(st)) if ((L[st[k][0]] <= ent) if sd > 0 else (H[st[k][0]] >= ent))), None)
                if jf is None: continue
                if any(((H[q] >= mmv) if sd > 0 else (L[q] <= mmv)) for q in range(j0 + 1, jf)): continue   # ціль уже взята — ордер скасовано
                rp = abs(ent - stp) / ent
                Rv, how = wfill(H, L, C, jf, NH, sd, ent, stp, mmv); tot += (10 / 3) * (Rv - cost(how, rp)); ok = True
            if ok:
                jr = int(RNG.integers(jk + 1, W1)); ec = C[jr]; rp = abs(mmv - sd * 0.618 * imp - stp) / (mmv - sd * 0.618 * imp)
                Rc, hc = walk(H, L, C, jr + 1, NH, sd, ec, ec * (1 - sd * rp), ec * (mmv / (mmv - sd * 0.618 * imp))); T.append((r.sym, r.y, sd, K, "SC дробовий 0.618/0.786/1.0 стоп 1.272 T1", tot, 10 * (Rc - cost(hc, rp)), rg))
P = pd.DataFrame(P1, columns=["s", "y", "sd", "rg", "mx"])
pr("ЧОМУ ПРОГРАЄ: найбільший відскок за 30 днів після руху ≥3R (у частках імпульсу) — за режимом BTC")
for sd, nm in ((-1, "SHORT"), (1, "LONG")):
    for rg, rn in ((-1, "BTC нижче 200-денної"), (1, "BTC вище 200-денної")):
        z = P[(P.sd == sd) & (P.rg == rg)]
        if len(z) < 10: continue
        pr(f"  {nm} · {rn}: {len(z)} · медіана {z.mx.median():.2f} · 3 з 4 ≤ {z.mx.quantile(.75):.2f} · частка, де відскок ≥0,786: {100*(z.mx >= .786).mean():.0f}% · ≥1,0: {100*(z.mx >= 1).mean():.0f}% · ≥1,272: {100*(z.mx >= 1.272).mean():.0f}% · ≥1,618: {100*(z.mx >= 1.618).mean():.0f}%")
X = pd.DataFrame(T, columns=["s", "y", "sd", "K", "tag", "u", "uc", "rg"])
pr(f"\nВАРІАНТИ: {X.groupby(['sd','K','tag']).ngroups} · угод-варіантів {len(X)}")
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
