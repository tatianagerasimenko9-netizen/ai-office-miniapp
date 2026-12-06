"""READ-ONLY. ВІДСКОК: ЯКА ЧАСТКА ПОВЕРТАЄТЬСЯ ДО ВХОДУ ПІСЛЯ ПЛЮСА І ЧИ ВИГІДНІШЕ ФІКСУВАТИ І ПЕРЕВІДКРИВАТИ (06.12.2026, власниця: «яка частка повертається до ентрі,
до зони входу, і звідти йде вище; можливо, краще фіксувати прибуток і перевідкривати»). Записано ДО запуску. ГІПОТЕЗА.
ДАНІ: угоди ВІДСКОКУ bounce_feat_wide (вхід, стоп; ціль 3R як у живому Офісі; до 48 год; SL першим), годинні свічки Binance (ф'ючерси). Набори: ЖИВІ правила (K ≥ 1, F = 2, T = 1, S/C) і ВСІ.
ЧАСТИНА 1. Шлях: серед угод, що дійшли до +k R (k = 1; 1,5; 2) — частка, що потім повернулась до входу (мінімум ≤ вхід); з них — частка, що після цього все ж дійшла до цілі, і частка, що впала до стопу.
ЧАСТИНА 2. Варіанти керування (порівнюємо з «тримати до цілі»):
  F_k — закрити все на +k R; F_k+П — закрити на +k R і поставити лімітну купівлю назад на вході (той самий стоп і ціль, до кінця тих самих 48 год; заповнення не на тій самій свічці);
  П_k — закрити половину на +k R, решту тримати; П_k+Б — те саме, і стоп решти в беззбиток. ДОПОВНЕННЯ (прохання власниці 06.12): Б_k — уся угода, стоп у беззбиток після +k R.
  $ на угоду при ризику $10, витрати 0,10% + 0,05% (+0,05% на стопах) на кожну угоду; різниця з базою по роках; «КРАЩЕ» = різниця > 0 у кожному році з n ≥ 20 і в обох періодах (до 2024 / 2025–26).
Використання: bn_refix_lab.py BOUNCE_FEAT_WIDE"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
BF = pd.read_csv(sys.argv[1]); pr = lambda *a: print(*a, flush=True)
FEE, SLP, TPR, HOLD = 0.001, 0.0005, 3.0, 48
SYMS = sorted(set(BF.sym))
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
need = {}
for s, g in BF.groupby("sym"):
    a = pd.Timestamp(g.tf.min(), unit="s").to_period("M"); b = pd.Timestamp(g.tf.max() + 3 * 86400, unit="s").to_period("M")
    need[s] = [str(p) for p in pd.period_range(a, b, freq="M")]
jobs = [(s, m) for s, ms in need.items() for m in ms]
H1 = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(1); jobs = []
    for s_, g in BF.groupby("sym"):
        t0 = int(g.tf.min()) - 86400; n_ = int((g.tf.max() - t0) / 3600) + 200; t_ = t0 - t0 % 3600 + 3600 * np.arange(n_)
        c_ = float(g.entry.iloc[0]) * np.exp(np.cumsum(rg.normal(0, 0.012, n_))); H1[s_] = list(zip(t_, c_ * 1.006, c_ * 0.994, c_))
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, jobs): H1.setdefault(s, []).extend(r)
H1 = {s: np.array(sorted(set(v))) for s, v in H1.items() if v}
pr(f"годинні свічки: {len(H1)} монет")
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp
def walk(h, l, c, i0, i1, e, sl, tp):
    for j in range(i0, i1):
        if l[j] <= sl: return -1.0, "sl", j
        if h[j] >= tp: return (tp - e) / (e - sl), "tp", j
    j = i1 - 1; return (c[j] - e) / (e - sl), "time", j
rows = []; P = []
for live, D in (("ЖИВІ правила", BF[(BF.K >= 1) & (BF.F == 2) & (BF["T"] == 1) & BF.grp.isin(["S", "C"])]), ("ВСІ відскоки", BF.drop_duplicates(["sym", "tf"]))):
    for q in D.itertuples():
        if q.sym not in H1: continue
        a = H1[q.sym]; t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; i = int(np.searchsorted(t, q.tf))
        if i >= len(t) - 2 or abs(t[i] - q.tf) > 3600: continue
        e, sl = float(q.entry), float(q.sl); R = e - sl
        if R <= 0: continue
        rp = R / e; tp = e + TPR * R; i1 = min(len(t), i + HOLD); y = pd.Timestamp(q.tf, unit="s").year
        Rb, hb, jb = walk(h, l, c, i, i1, e, sl, tp); base = 10 * (Rb - cost(hb, rp))
        out = {"live": live, "y": y, "base": base}
        for k in (1.0, 1.5, 2.0):
            lv = e + k * R; jk = None
            for j in range(i, i1):
                if l[j] <= sl: break
                if h[j] >= lv: jk = j; break
                if h[j] >= tp: break
            if jk is None:
                for key in ("F", "FP", "H", "HB", "BE"): out[f"{key}{k}"] = base
                continue
            # шлях після +kR
            back = next((j for j in range(jk + 1, i1) if l[j] <= e), None)
            if back is not None:
                Ra, ha, ja = walk(h, l, c, back, i1, e, sl, tp) if l[back] > sl else (-1.0, "sl", back)
                P.append((live, y, k, 1, ha))
            else: P.append((live, y, k, 0, ""))
            f1 = 10 * (k - cost("tp", rp)); out[f"F{k}"] = f1
            # перевідкрити на вході
            fill = next((j for j in range(jk + 1, i1) if l[j] <= e), None); re_ = 0.0
            if fill is not None:
                if l[fill] <= sl: re_ = 10 * (-1.0 - cost("sl", rp))
                else: R2, h2, _ = walk(h, l, c, fill + 1, i1, e, sl, tp); re_ = 10 * (R2 - cost(h2, rp))
            out[f"FP{k}"] = f1 + re_
            # половина
            Rr, hr, _ = walk(h, l, c, jk + 1, i1, e, sl, tp); out[f"H{k}"] = 0.5 * f1 + 0.5 * 10 * (Rr - cost(hr, rp))
            Rz, hz = 0.0, "be"                                                               # решта: стоп у беззбиток (вхід), ціль та сама
            for j in range(jk + 1, i1):
                if l[j] <= e: Rz, hz = 0.0, "be"; break
                if h[j] >= tp: Rz, hz = TPR, "tp"; break
            else: Rz, hz = (c[i1 - 1] - e) / R, "time"
            out[f"HB{k}"] = 0.5 * f1 + 0.5 * 10 * (Rz - cost("tp", rp))
            Rq, hq = None, None                                                               # уся угода: стоп у беззбиток після +k R
            for j in range(jk + 1, i1):
                if l[j] <= e: Rq, hq = 0.0, "be"; break
                if h[j] >= tp: Rq, hq = TPR, "tp"; break
            if Rq is None: Rq, hq = (c[i1 - 1] - e) / R, "time"
            out[f"BE{k}"] = 10 * (Rq - cost("tp", rp))
        rows.append(out)
X = pd.DataFrame(rows); PP = pd.DataFrame(P, columns=["live", "y", "k", "back", "how"])
for live in ("ЖИВІ правила", "ВСІ відскоки"):
    Z = X[X.live == live]; Q = PP[PP.live == live]
    pr(f"\n=== {live}: {len(Z)} угод · тримати до цілі ${Z.base.mean():+.2f}/угоду, разом ${Z.base.sum():+.0f}, виграшних {100*(Z.base > 0).mean():.0f}% ===")
    pr("ЧАСТИНА 1. ШЛЯХ ПІСЛЯ ПЛЮСА")
    for k in (1.0, 1.5, 2.0):
        q = Q[Q.k == k]; b = q[q.back == 1]
        if len(q) == 0: continue
        pr(f"  дійшли до +${10*k:.0f}: {len(q)} ({100*len(q)/len(Z):.0f}% угод) · потім повернулись до входу: {100*q.back.mean():.0f}% · з тих, що повернулись: до цілі {100*(b.how == 'tp').mean():.0f}%, до стопу {100*(b.how == 'sl').mean():.0f}%, за часом {100*(b.how == 'time').mean():.0f}%")
    pr("ЧАСТИНА 2. КЕРУВАННЯ ($ на угоду; різниця з «тримати до цілі»; по роках різниця)")
    ys = [y for y in sorted(Z.y.unique()) if (Z.y == y).sum() >= 20]
    for key, nm in (("F", "закрити все на"), ("FP", "закрити і перевідкрити на вході після"), ("H", "закрити половину на"), ("HB", "половина + беззбиток після"), ("BE", "уся угода: стоп у беззбиток після")):
        for k in (1.0, 1.5, 2.0):
            col = f"{key}{k}"; d = Z[col] - Z.base; by = [d[Z.y == y].mean() for y in ys]
            a, b = d[Z.y <= 2024], d[Z.y >= 2025]; ok = len(ys) >= 3 and all(v > 0 for v in by) and a.mean() > 0 and b.mean() > 0
            pr(f"  {nm} +${10*k:.0f}: ${Z[col].mean():+.2f}/угоду (разом ${Z[col].sum():+.0f}, виграшних {100*(Z[col] > 0).mean():.0f}%) · різниця ${d.mean():+.2f} · до 2024 ${a.mean():+.2f} / 2025–26 ${b.mean():+.2f} · "
               + " ".join(f"{y}:{v:+.2f}" for y, v in zip(ys, by)) + ("   <<< КРАЩЕ" if ok else ""))
