"""READ-ONLY. ВІДКРИТІ ПОЗИЦІЇ, ФАНДИНГ, НАТОВП, «ХТО ТИСНЕ» — як позначка до наших сигналів (01.12.2026, прохання власниці після chartsgg). Записано ДО запуску. ГІПОТЕЗА.
Попередня перевірка (журнал J, 16.11.2026): лише СВІНГ, 12 монет — усі групи в плюсі; слабкі натяки: «натовп разом з угодою» гірше, taker «за угодою» краще.
Тепер: СВІНГ (42 монети, 2022–2026) + ПРОБІЙ + ІНТРАДЕЙ (12 монет, 2024–2026) — угоди з signal_life_lab (результат на хвилинках, ризик $10, комісія 0,10%).
ДАНІ (Binance USDT-M, data.binance.vision): metrics 5 хв (sum_open_interest_value, count_long_short_ratio, sum_taker_long_short_vol_ratio) з грудня 2021; фандинг — останній до сигналу.
ОЗНАКИ на момент сигналу t (лише минуле; «за нас» = у бік угоди):
  OI24     зміна відкритих позицій за 24 год, %: падають < −3 · рівно −3…+3 · ростуть > +3
  НАТОВП   рахунки лонг/шорт (count_long_short_ratio): «натовп за нас» — більшість рахунків у бік нашої угоди (LONG і ratio > 1; SHORT і ratio < 1)
  TAKER    середнє sum_taker_long_short_vol_ratio за останню годину: «тиснуть за нас» — ratio > 1 для LONG / < 1 для SHORT
  ФАНДИНГ  останній фандинг × напрям: «ми платимо» (> +0,01% — натовп у наш бік і переплачує) · «нам платять» (< 0) · нейтрально
«ПРАЦЮЄ» = група краща за решту сигналів у КОЖНОМУ році (n ≥ 80 у році) — тоді це кандидат у позначку на картці; «гірше в кожному році» — кандидат у ⚠️.
ДОПОВНЕННЯ 1 (01.12.2026, питання власниці: «якщо натовп уже в наш бік і може розвернутися — може, не пропускати, а фіксувати прибуток раніше?»). Записано ДО запуску.
  Лише ІНТРАДЕЙ, групи: «натовп дуже за нас» (ті самі пороги), «тиснуть проти нас», «решта». Варіанти виходу (ціни стопа й цілі ті самі):
  як зараз · усе закрити на +0,5R · усе на +1R · усе на +2R · половину на +1R і стоп решти в нуль. hit/be — з signal_life_lab (досягнуто до кінця угоди).
  «КРАЩЕ» = більше $ на сигнал, ніж «як зараз», у кожному році (2024, 2025, 2026); і окремо — чи варіант виводить групу в плюс у кожному році.
Використання: market_lab.py ROWS_DIR FUNDING_DIR"""
import io, os, sys, zipfile, urllib.request, urllib.error, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
RD, FD = sys.argv[1], sys.argv[2]; FEE = 0.001
X = pd.concat([pd.read_csv(f"{RD}/{f}") for f in sorted(os.listdir(RD)) if ".csv" in f], ignore_index=True)
X = X[X.ts >= 1638316800 + 2 * 86400].drop_duplicates(["sym", "strat", "ts", "side"]).copy(); X["u"] = 10 * (X.R - FEE / X.rp)
print(f"угод із періоду, де є дані metrics: {len(X)} · " + ", ".join(f"{k} {v}" for k, v in X.strat.value_counts().items()), flush=True)


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
    return None


def day(j):
    s, d = j; raw = get(f"https://data.binance.vision/data/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip"); out = []
    if raw:
        z = zipfile.ZipFile(io.BytesIO(raw))
        for ln in z.read(z.namelist()[0]).decode().splitlines()[1:]:
            p = ln.split(",")
            try: out.append((int(dt.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()), float(p[3] or "nan"), float(p[6] or "nan"), float(p[7] or "nan")))
            except Exception: pass
    return s, out


jobs = set()
for s, ts in zip(X.sym, X.ts):
    for k in (0, 1):
        jobs.add((s, (dt.datetime.fromtimestamp(ts, dt.timezone.utc) - dt.timedelta(days=k)).strftime("%Y-%m-%d")))
print(f"денних файлів metrics: {len(jobs)}", flush=True)
MET = {}
with ThreadPoolExecutor(32) as ex:
    for s, rows in ex.map(day, sorted(jobs)): MET.setdefault(s, []).extend(rows)
MET = {s: np.array(sorted(set(r)), dtype=float) for s, r in MET.items() if r}
FUND = {}
for s in X.sym.unique():
    p = f"{FD}/{s}.csv"
    if os.path.exists(p):
        f = pd.read_csv(p); t = np.where(f.calc_time > 1e11, f.calc_time // 1000, f.calc_time); FUND[s] = (t.astype(float), f.last_funding_rate.to_numpy(float))


def feats(s, ts):
    m = MET.get(s); oi24 = ls = tk = fu = np.nan
    if m is not None and len(m):
        t = m[:, 0]; i = int(np.searchsorted(t, ts, side="right")) - 1
        if i >= 0 and ts - t[i] <= 900:
            j = int(np.searchsorted(t, ts - 86400, side="right")) - 1
            if j >= 0 and abs(t[j] - (ts - 86400)) <= 900 and m[j, 1] > 0: oi24 = 100 * (m[i, 1] / m[j, 1] - 1)
            ls = m[i, 2]; k = int(np.searchsorted(t, ts - 3600, side="right")); w = m[k:i + 1, 3]; w = w[w > 0]
            if len(w): tk = float(np.exp(np.mean(np.log(w))))
    f = FUND.get(s)
    if f is not None:
        i = int(np.searchsorted(f[0], ts, side="right")) - 1
        if i >= 0 and ts - f[0][i] <= 9 * 3600: fu = f[1][i]
    return oi24, ls, tk, fu


F = np.array([feats(s, ts) for s, ts in zip(X.sym, X.ts)]); X["oi24"], X["ls"], X["tk"], X["fu"] = F[:, 0], F[:, 1], F[:, 2], F[:, 3]
sd = X.side.to_numpy(float)
X["crowd"] = np.where(X.ls.notna(), np.sign(np.log(X.ls.clip(lower=1e-6))) * sd, np.nan)
X["press"] = np.where(X.tk.notna(), np.sign(np.log(X.tk.clip(lower=1e-6))) * sd, np.nan)
X["pay"] = X.fu * sd
print("заповнено: " + ", ".join(f"{c} {100*X[c].notna().mean():.0f}%" for c in ("oi24", "ls", "tk", "fu")), flush=True)

for strat, T in X.groupby("strat", sort=False):
    ys = sorted(T.year.unique()); mon = (T.ts.max() - T.ts.min()) / 86400 / 30.4
    print(f"\n################ {strat}: угод {len(T)}, ${T.u.mean():+.2f} на сигнал · по роках: " + " | ".join(f"{y}: {T[T.year==y].u.mean():+.2f} ({(T.year==y).sum()})" for y in ys))
    def ln(nm, m):
        x = T[m]; r = T[~m & m.notna()] if False else T[~m]
        if len(x) < 100: print(f"  {nm:46s} n={len(x)} — замало"); return
        d = []; cells = []
        for y in ys:
            a = x[x.year == y].u; b = r[r.year == y].u
            cells.append(f"{a.mean():+.2f}" if len(a) >= 80 else "—")
            if len(a) >= 80 and len(b) >= 80: d.append(a.mean() - b.mean())
        tag = ""
        if len(d) == len(ys) and all(v > 0 for v in d): tag = "   <<< КРАЩЕ за решту в кожному році"
        if len(d) == len(ys) and all(v < 0 for v in d): tag = "   <<< ГІРШЕ за решту в кожному році"
        print(f"  {nm:46s} n={len(x):5d} ({100*len(x)/len(T):2.0f}%) · ${x.u.mean():+.2f} на сигнал (решта {r.u.mean():+.2f}) · за місяць {x.u.sum()/mon:+.0f} $ · по роках: " + " | ".join(cells) + tag)
    print("-- відкриті позиції за 24 год"); ln("падають (< −3%)", T.oi24 < -3); ln("рівно (−3…+3%)", (T.oi24 >= -3) & (T.oi24 <= 3)); ln("ростуть (> +3%)", T.oi24 > 3); ln("ростуть сильно (> +10%)", T.oi24 > 10)
    print("-- натовп (рахунки лонг/шорт)"); ln("натовп за нас", T.crowd > 0); ln("натовп проти нас", T.crowd < 0)
    q = T.ls.quantile([.2, .8]).to_numpy() if T.ls.notna().any() else [np.nan, np.nan]
    print(f"  (пороги «дуже за нас»: LONG — ratio > {q[1]:.3f}; SHORT — ratio < {q[0]:.3f})")
    ln("натовп дуже за нас (20% найбільших у наш бік)", ((T.side > 0) & (T.ls > q[1])) | ((T.side < 0) & (T.ls < q[0])))
    print("-- хто тисне (taker, остання година)"); ln("тиснуть за нас", T.press > 0); ln("тиснуть проти нас", T.press < 0)
    print("-- фандинг"); ln("ми платимо (> +0,01%)", T.pay > 0.0001); ln("нейтрально (0…+0,01%)", (T.pay >= 0) & (T.pay <= 0.0001)); ln("нам платять (< 0)", T.pay < 0)
    print("-- поєднання"); ln("позиції ростуть + тиснуть за нас", (T.oi24 > 3) & (T.press > 0)); ln("позиції ростуть + натовп проти нас", (T.oi24 > 3) & (T.crowd < 0))
    ln("натовп проти + тиснуть за нас", (T.crowd < 0) & (T.press > 0)); ln("натовп за нас + ми платимо", (T.crowd > 0) & (T.pay > 0.0001))


print("\n################ ДОПОВНЕННЯ 1. ІНТРАДЕЙ: пропускати чи брати і фіксувати раніше")
T = X[X.strat == "ІНТРАДЕЙ"].copy()
if len(T) and "hit1" in T:
    q = T.ls.quantile([.2, .8]).to_numpy(); fee = FEE / T.rp
    ext = ((T.side > 0) & (T.ls > q[1])) | ((T.side < 0) & (T.ls < q[0]))
    V = [("як зараз", T.R), ("усе закрити на +0,5R", np.where(T.hit05 == 1, 0.5, T.R)), ("усе закрити на +1R", np.where(T.hit1 == 1, 1.0, T.R)),
         ("усе закрити на +2R", np.where(T.hit2 == 1, 2.0, T.R)), ("половину на +1R, решта стоп у нуль", np.where(T.hit1 == 1, 0.5 * 1 + 0.5 * T.be1, T.R))]
    ys = sorted(T.year.unique())
    for gn, m in (("натовп дуже за нас", ext), ("тиснуть проти нас", T.press < 0), ("решта (не натовп дуже за нас)", ~ext)):
        Z = T[m]; print(f"-- {gn}: n={len(Z)}")
        base = None
        for nm, r in V:
            u = pd.Series(10 * (np.asarray(r, float)[m.to_numpy()] - fee[m].to_numpy()), index=Z.index); by = [u[Z.year == y].mean() for y in ys]
            if base is None: base = by
            tag = "   <<< КРАЩЕ в кожному році" if nm != "як зараз" and all(a > b for a, b in zip(by, base)) else ""
            tag += "   (у плюсі в кожному році)" if all(v > 0 for v in by) else ""
            print(f"  {nm:38s} ${u.mean():+.2f} на сигнал · по роках: " + " | ".join(f"{v:+.2f}" for v in by) + tag)
