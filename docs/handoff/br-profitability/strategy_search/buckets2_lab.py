"""READ-ONLY. «ВІДРА» (ІНВЕСТИЦІЇ НА СПОТІ) З УРАХУВАННЯМ ЗНАХІДОК 06.12.2026 (власниця: «як прописати сьогоднішні знахідки у відра і скільки б на $4 000 заробили або втратили — перевір»).
Записано ДО запуску. ГІПОТЕЗА. Капітал $4 000, без плеча і без стопа (спот), комісія 0,10% за дію; денні свічки (ф'ючерси Binance як наближення споту).
ВІДРО = частина капіталу, що купується лімітом на рівні і продається на своїй цілі; продаж — не раніше наступного дня. Монети: BTC, ETH, кошик із 8 великих (порівну).
ВАРІАНТИ:
  В0 як було (spot_lab, журнал AI): рівні −10%, −20%, … −80% від 90-денного максимуму (8 відер), продаж — повернення до того максимуму.
  В1 «ЛИШЕ ПІСЛЯ ОБВАЛУ» (журнал DP: після капітуляції відскоки великі, LONG/ВІДСКОК заробляють): 5 відер на −30, −40, −50, −60, −70% від 90-денного максимуму;
     продаж: (а) +25% від ціни відра; (б) повернення половини падіння (ціна = максимум − 0,5 × (максимум − ціна відра)) — «типовий відскок» (DR–DS); (в) повернення до максимуму.
  В2 «ЛИШЕ НА ВЕДМЕЖОМУ РИНКУ» (BTC нижче 200-денної): сітка В0, але нові відра купуються лише коли BTC нижче 200-денної; продаж — до максимуму або коли монета знову вище своєї 200-денної.
  В3 «ВІДРО ВІДСКОКУ»: купівля, коли за 3 дні монета впала ≥ 20% і вона ≥ 40% нижче 90-денного максимуму (1/5 капіталу, до 5 відер); продаж +25% або через 30 днів.
  Еталон: купити і тримати.
Показуємо: кінцевий капітал, % і % на рік, найбільша просадка (за денними закриттями), по роках, дій на рік; вікна 2020→2026 і 2022→2026.
Використання: buckets2_lab.py"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
pr = lambda *a: print(*a, flush=True); FEE = 0.001; CAP = 4000.0
SY = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "XRPUSDT", "ADAUSDT", "LINKUSDT", "LTCUSDT", "SOLUSDT"]
def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
def kl(j):
    s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1d/{s}-1d-{ym}.zip"); out = []
    if raw:
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1d-{ym}.csv").decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 86400000, float(p[1]), float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out
jobs = []; d = dt.date(2019, 9, 1)
while d <= dt.date(2026, 11, 1):
    jobs += [(s, d.strftime("%Y-%m")) for s in SY]; d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
R = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(5); jobs = []
    for s in SY:
        n_ = 2600; dd_ = 18140 + np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0.0004, 0.035, n_))); R[s] = list(zip(dd_, c_, c_ * 1.02, c_ * 0.98, c_))
with ThreadPoolExecutor(24) as ex:
    for s, r in ex.map(kl, jobs): R.setdefault(s, []).extend(r)
DF = {}
for s, v in R.items():
    if v: d_ = pd.DataFrame(sorted(set(v)), columns=["d", "o", "h", "l", "c"]).drop_duplicates("d").set_index("d"); DF[s] = d_
pr(f"денні свічки: {len(DF)} монет")
BT = DF["BTCUSDT"]; BMA = BT.c.rolling(200, min_periods=150).mean()
def sim(s, d0, cap, levels, sell, gate=None, bounce=False):
    D = DF[s].loc[d0:]; full = DF[s]; hi = full.h.rolling(90, min_periods=20).max().shift(1); ma = full.c.rolling(200, min_periods=150).mean()
    cash = cap; B = {}; eq = []; acts = 0; per = cap / len(levels) if levels else cap / 5
    for d, r in D.iterrows():
        for k in list(B):
            u, px, ref, din = B[k]
            if d <= din: continue
            if sell == "tp25": tgt = px * 1.25
            elif sell == "half": tgt = ref - 0.5 * (ref - px)
            elif sell == "tohigh": tgt = ref
            elif sell == "ma": tgt = None
            elif sell == "tp25_30": tgt = px * 1.25
            hit = (tgt is not None and r.h >= tgt); sp = max(tgt, r.o) if hit else None
            if sell == "ma" and pd.notna(ma.get(d)) and r.c > ma[d]: hit, sp = True, r.c
            if sell == "ma" and not hit and r.h >= ref: hit, sp = True, max(ref, r.o)
            if sell == "tp25_30" and not hit and d - din >= 30: hit, sp = True, r.c
            if hit: cash += u * sp * (1 - FEE); del B[k]; acts += 1
        ref = hi.get(d, np.nan)
        ok = True if gate is None else gate(d)
        if pd.notna(ref) and ok:
            if bounce:
                prev = full.c.get(d - 3, np.nan)
                if pd.notna(prev) and r.c <= prev * 0.8 and r.c <= ref * 0.6 and len(B) < 5 and cash >= per * 0.999:
                    k = max(B) + 1 if B else 1; cash -= per; B[k] = (per * (1 - FEE) / r.c, r.c, ref, d); acts += 1
            else:
                for k, lv in enumerate(levels):
                    p_ = ref * (1 - lv)
                    if k not in B and r.l <= p_ and cash >= per * 0.999:
                        px = min(r.o, p_); cash -= per; B[k] = (per * (1 - FEE) / px, px, ref, d); acts += 1
        eq.append((d, cash + sum(u * r.c for u, _, _, _ in B.values())))
    return pd.Series(dict(eq)), acts
def rep(name, eq, acts):
    eq = eq.dropna(); yrs = (eq.index[-1] - eq.index[0]) / 365.0; tot = eq.iloc[-1] / CAP - 1; cagr = (eq.iloc[-1] / CAP) ** (1 / yrs) - 1 if eq.iloc[-1] > 0 else -1
    dd = (eq / eq.cummax() - 1).min(); Y = pd.Series(pd.to_datetime(eq.index * 86400, unit="s").year, index=eq.index); py = []
    for y in sorted(set(Y)):
        e = eq[Y == y]; prev = eq[Y < y]; b = prev.iloc[-1] if len(prev) else CAP; py.append(f"{y}:{100*(e.iloc[-1]/b-1):+.0f}%")
    pr(f"  {name:62s}: ${eq.iloc[-1]:7,.0f} ({100*tot:+5.0f}%, {100*cagr:+4.0f}%/рік) · просадка {100*dd:4.0f}% · дій на рік ≈ {acts/yrs:.0f} · {' '.join(py)}".replace(",", " "))
bear = lambda d: pd.notna(BMA.get(d - 1)) and BT.c.get(d - 1, np.nan) < BMA.get(d - 1)
G8 = [0.1 * k for k in range(1, 9)]; G5 = [0.3, 0.4, 0.5, 0.6, 0.7]
for wn, d0 in (("2020→2026", int(pd.Timestamp("2020-03-01").timestamp() // 86400)), ("2022→2026", int(pd.Timestamp("2022-01-01").timestamp() // 86400))):
    pr(f"\n=== {wn}, капітал $4 000 ===")
    for nm, ss in (("BTC", ["BTCUSDT"]), ("ETH", ["ETHUSDT"]), ("кошик 8 великих", [s for s in SY if s in DF])):
        ss = [s for s in ss if DF[s].index.min() <= d0 + 5]
        def run(**kw):
            parts = [sim(s, d0, CAP / len(ss), **kw) for s in ss]; idx = parts[0][0].index
            for p in parts[1:]: idx = idx.union(p[0].index)
            return sum(p[0].reindex(idx).ffill().fillna(CAP / len(ss)) for p in parts), sum(p[1] for p in parts)
        pr(f" {nm}:")
        hold = sum((CAP / len(ss)) / DF[s].c.loc[d0:].iloc[0] * DF[s].c.loc[d0:] for s in ss); rep("еталон: купити і тримати", hold, len(ss))
        rep("В0 як було: −10…−80%, продаж до максимуму", *run(levels=G8, sell="tohigh"))
        rep("В1 лише після обвалу −30…−70%, продаж +25%", *run(levels=G5, sell="tp25"))
        rep("В1 лише після обвалу −30…−70%, продаж на половині падіння", *run(levels=G5, sell="half"))
        rep("В1 лише після обвалу −30…−70%, продаж до максимуму", *run(levels=G5, sell="tohigh"))
        rep("В2 лише на ведмежому ринку BTC, продаж до максимуму", *run(levels=G8, sell="tohigh", gate=bear))
        rep("В2 лише на ведмежому ринку BTC, продаж над 200-денною", *run(levels=G8, sell="ma", gate=bear))
        rep("В3 відро відскоку (−20% за 3 дні, −40% від макс.), +25% або 30 дн", *run(levels=[], sell="tp25_30", bounce=True))
