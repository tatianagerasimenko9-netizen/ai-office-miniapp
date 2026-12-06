"""READ-ONLY. ПЕРЕЗАХІД У НАПРЯМКУ СВІНГУ НА ВІДСКОКУ (06.12.2026, ідея власниці: «перший імпульс сильніший за тимчасовий відскок; ціну не добивають 1% до тейку,
а потім усе одно йдуть оновлювати мінімум — увійти знову на відскоку, стоп вище, тейк на оновлення мінімуму»). Записано ДО запуску. ГІПОТЕЗА; рівні Фібоначчі — ЗОВНІШНЄ (класичний теханаліз).
ДАНІ: історія СВІНГу swmfe_trades.csv (9 415 угод, 42 монети, 2022–2026; тейк 6R, до 10 діб) + 4-год свічки Binance (ф'ючерси).
ІМПУЛЬС: від входу СВІНГу e рахуємо найкращу ціну m (для SHORT — мінімум). Імпульс «сильний», коли рух ≥ K R (K ∈ 3, 4, 5; R = відстань стопу СВІНГу).
ЧАСТИНА 1 (без угод, «чи правда, що потім оновлюють»): для угод, що дійшли до ≥ K R і НЕ взяли тейк — як часто ціна протягом 30 / 60 днів після кінця угоди
  (а) оновлює m, (б) доходить до тейку СВІНГу; і наскільки високо відкочує (у частках імпульсу e→m) до оновлення.
ЧАСТИНА 2 (угода): після досягнення K R, поки m не оновлено, ціна відкочує до рівня e − f·(e − m)·(−1 для LONG), f ∈ {0,382; 0,5; 0,618} (вікно 30 днів від моменту K R).
  ВХІД A — лімітом на рівні; ВХІД B — після підтвердження слабкості: торкнулись рівня і потім 4-год закриття нижче мінімуму попередньої 4-год свічки (для SHORT) протягом 3 днів.
  СТОП: S1 — рівень 0,786 імпульсу; S2 — вхід СВІНГу e (+0,3%). ЦІЛЬ: T1 — повтор m; T2 — m мінус 0,25 імпульсу (нове дно). До 30 днів; стоп першим; витрати 0,10% + 0,05% (+0,05% на стопі); ризик $10.
  Одна угода на угоду СВІНГу; якщо кілька угод СВІНГу однієї монети перекриваються — береться перша (не дублювати).
  КОНТРОЛЬ: той самий напрям у випадковий 4-год бар того самого вікна з тими самими % стопу і цілі (зерно 7).
  «ПРАЦЮЄ» = плюс у кожному році з n ≥ 15, краще за контроль, і плюс окремо 2022–24 і 2025–26. Окремо SHORT / LONG, BTC/ETH/SOL.
Використання: sw_reentry_lab.py swmfe_trades.csv"""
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
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp


def walk(h, l, c, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return sd * (c[j] - e) / risk, "time"


RNG = np.random.default_rng(7); P1 = []; T = []; busy = {}
for r in SW.itertuples():
    if r.sym not in B4: continue
    t4, H, L, C = B4[r.sym]; i = int(np.searchsorted(t4, r.ts))
    if i >= len(C) - 10 or abs(t4[i] - r.ts) > 1: continue
    if busy.get(r.sym, -1) >= i: continue
    sd = int(r.side); e = C[i]; R = e * r.risk_pct; sl0 = e - sd * R; tp0 = e + sd * TPR * R
    # життя угоди СВІНГу
    end = min(len(C) - 1, i + HOLD); how0 = "time"
    for j in range(i + 1, min(len(C), i + 1 + HOLD)):
        if (L[j] <= sl0) if sd > 0 else (H[j] >= sl0): end, how0 = j, "sl"; break
        if (H[j] >= tp0) if sd > 0 else (L[j] <= tp0): end, how0 = j, "tp"; break
    busy[r.sym] = end
    best = (lambda j: H[j]) if sd > 0 else (lambda j: L[j]); adv = (lambda j: L[j]) if sd > 0 else (lambda j: H[j])
    m = e; kR = None; mfe = 0.0
    for j in range(i + 1, end + 1):
        m = max(m, H[j]) if sd > 0 else min(m, L[j]); mfe = sd * (m - e) / R
    # ЧАСТИНА 1: угоди, що дійшли до ≥K R, але не взяли тейк
    if how0 != "tp" and mfe >= 3:
        row = [r.sym, r.y, sd, mfe]
        for days in (30, 60):
            j1 = min(len(C), end + 1 + 6 * days); seg = range(end + 1, j1)
            renew = next((j for j in seg if ((H[j] > m) if sd > 0 else (L[j] < m))), None); hit = next((j for j in seg if ((H[j] >= tp0) if sd > 0 else (L[j] <= tp0))), None)
            row += [renew is not None, hit is not None]
            if days == 60:
                stop_at = renew if renew is not None else j1 - 1; worst = max((sd * (m - adv(j)) for j in range(end + 1, stop_at + 1)), default=0.0)
                row += [worst / abs(e - m) if e != m else 0.0]
        P1.append(row)
    # ЧАСТИНА 2: перезахід на відскоку
    for K in (3, 4, 5):
        m = e; jk = None
        for j in range(i + 1, end + 1):
            m = max(m, H[j]) if sd > 0 else min(m, L[j])
            if sd * (m - e) / R >= K: jk = j; break
        if jk is None: continue
        W1 = min(len(C), jk + 1 + 180); imp = abs(e - m)
        for f in (0.382, 0.5, 0.618):
            mm = m; done = False
            for j in range(jk + 1, W1):
                if (H[j] > mm) if sd > 0 else (L[j] < mm):
                    mm = max(mm, H[j]) if sd > 0 else min(mm, L[j]); continue
                imp = abs(e - mm); lvl = mm - sd * f * imp
                if (L[j] <= lvl) if sd > 0 else (H[j] >= lvl):
                    for mode in ("A", "B"):
                        if mode == "A": je, ent = j, lvl
                        else:
                            je = None
                            for q in range(j + 1, min(W1, j + 19)):
                                if (C[q] > H[q - 1]) if sd > 0 else (C[q] < L[q - 1]): je = q; break
                            if je is None: continue
                            ent = C[je]
                        for sn, slv in (("S1 0,786", mm - sd * 0.786 * imp), ("S2 вхід СВІНГу", e * (1 - sd * 0.003))):
                            rp = abs(ent - slv) / ent
                            if rp < 0.003 or (sd * (ent - slv) <= 0): continue
                            for tn, tpv in (("T1 повтор", mm), ("T2 нове дно", mm + sd * 0.25 * imp)):
                                if sd * (tpv - ent) <= 0: continue
                                Rv, how = walk(H, L, C, je + (0 if mode == "A" else 1), 180, sd, ent, slv, tpv)
                                if mode == "A" and how == "sl" and ((L[je] <= slv) if sd > 0 else (H[je] >= slv)): pass
                                jr = int(RNG.integers(jk + 1, W1)); ec = C[jr]; Rc, hc = walk(H, L, C, jr + 1, 180, sd, ec, ec * (1 - sd * rp), ec * (tpv / ent))
                                T.append((r.sym, r.y, sd, K, f, mode, sn, tn, 10 * (Rv - cost(how, rp)), 10 * (Rc - cost(hc, rp)), how))
                    done = True; break
            if done: pass
P = pd.DataFrame(P1, columns=["s", "y", "sd", "mfe", "rn30", "tp30", "rn60", "tp60", "worst"])
pr("ЧАСТИНА 1. СВІНГ дійшов далеко, але тейк не взяв — що було далі (після закриття угоди)")
for k in (3, 4, 5):
    for sd, nm in ((-1, "SHORT"), (1, "LONG")):
        z = P[(P.mfe >= k) & (P.sd == sd)]
        if len(z) < 10: continue
        pr(f"  {nm}, дійшов до ≥{k}R: {len(z)} угод · оновили найкращу ціну за 30 дн {100*z.rn30.mean():.0f}%, за 60 дн {100*z.rn60.mean():.0f}% · дійшли до тейку за 30 дн {100*z.tp30.mean():.0f}%, за 60 дн {100*z.tp60.mean():.0f}%"
           f" · відкат до оновлення (частка імпульсу): медіана {z.worst.median():.2f}, 3 з 4 ≤ {z.worst.quantile(.75):.2f}, 9 з 10 ≤ {z.worst.quantile(.9):.2f}")
X = pd.DataFrame(T, columns=["s", "y", "sd", "K", "f", "mode", "sn", "tn", "u", "uc", "how"])
pr(f"\nЧАСТИНА 2. ПЕРЕЗАХІД на відскоку ($ на угоду, ризик $10). Усього варіантів-угод: {len(X)}")
res = []
for key, z in X.groupby(["sd", "K", "f", "mode", "sn", "tn"]):
    if len(z) < 40: continue
    ys = [y for y in sorted(z.y.unique()) if (z.y == y).sum() >= 15]; by = [z[z.y == y].u.mean() for y in ys]
    a, b = z[z.y <= 2024].u, z[z.y >= 2025].u
    ok = len(ys) >= 3 and all(v > 0 for v in by) and z.u.mean() > z.uc.mean() and len(a) >= 15 and len(b) >= 15 and a.mean() > 0 and b.mean() > 0
    big = z[z.s.isin(["BTCUSDT", "ETHUSDT", "SOLUSDT"])]
    res.append((ok, z.u.mean(), key, len(z), (z.u > 0).mean(), z.uc.mean(), a.mean(), b.mean(), big.u.mean() if len(big) else np.nan, len(big), " ".join(f"{y}:{v:+.2f}({(z.y == y).sum()})" for y, v in zip(ys, by)), z.u.sum()))
res.sort(key=lambda x: (-x[0], -x[1]))
for ok, mu, (sd, K, f, mode, sn, tn), n, wr, ctl, a, b, bg, nb, ys, tot in res:
    pr(f"  {'SHORT' if sd < 0 else 'LONG '} ≥{K}R · відкат {f:.3f} · вхід {'лімітом' if mode == 'A' else 'після слабкості'} · {sn} · {tn}: {n} угод · ${mu:+.2f}/угоду (разом ${tot:+.0f}) · виграшних {100*wr:.0f}%"
       f" · навмання ${ctl:+.2f} · 2022–24 ${a:+.2f} / 2025–26 ${b:+.2f} · BTC/ETH/SOL ${bg:+.2f} ({nb}) · {ys}" + ("   <<< ПРАЦЮЄ" if ok else ""))
