"""READ-ONLY. ВІДКРИТИЙ СВІНГ / ПРОБІЙ: що робити, коли ПІД ЧАС угоди натовп стає «дуже за нас» (або «дуже проти нас») (01.12.2026, питання власниці:
«якщо свінг уже відкритий у цю сторону, а натовп уже в наш бік — фіксувати, перезайти, як поводитись?»). Записано ДО запуску. ГІПОТЕЗА.
УГОДИ: signal_life_lab rows (СВІНГ 42 монети: Stop Loss 3 ATR, Take Profit 18 ATR = 6R, до 10 діб; ПРОБІЙ: Take Profit 2R, до 3 діб). Вхід = ціна закриття бару сигналу;
  Stop Loss = вхід × (1 − напрям × rp); ціни відновлюємо з rp. Шлях угоди — годинні свічки Binance USDT-M (місячні архіви).
ПОДІЯ (перевіряємо щогодини, на закритті години, поки угода жива; береться ПЕРША):
  «натовп дуже за нас»  — рахунки лонг/шорт (count_long_short_ratio, metrics 5 хв) за межею 20% крайніх у бік угоди; пороги з market_lab:
                           СВІНГ: LONG > 2,973 · SHORT < 1,379; ПРОБІЙ: LONG > 2,896 · SHORT < 1,241.
  «натовп дуже проти нас» — дзеркально: СВІНГ: LONG < 1,379 · SHORT > 2,973; ПРОБІЙ: LONG < 1,241 · SHORT > 2,896.
ВАРІАНТИ з моменту події (ціна p — закриття години події):
  A тримати як є · B закрити все за p · C закрити половину за p, решту тримати · D закрити половину за p, Stop Loss решти — у вхід ·
  E докупити: друга угода за p, Stop Loss і Take Profit — ті самі ціни, ризик $10 від p.
  Усі варіанти рахуються на тих самих годинних свічках (стоп першим у спірній годині), до того самого кінця строку угоди. Ризик $10, комісія 0,10% (для E — окремо за докупівлю).
ДОПОВНЕННЯ 1 (01.12.2026, після першого запуску; записано ДО другого): КОНТРОЛЬ для E — та сама докупівля, але у ВИПАДКОВУ годину, поки угода жива
  (для кожної угоди з подією — випадкова година між входом і кінцем угоди, зерно 7). «Докупівля після події працює» = докупівля після події краща за випадкову в кожному році (n ≥ 50).
«КРАЩЕ» = більше $ на угоду з подією, ніж A, у КОЖНОМУ році з n ≥ 50. Окремо: як угоди з подією закінчуються порівняно з угодами без події (тримання).
Використання: trade_crowd_lab.py ROWS_DIR"""
import io, os, sys, zipfile, urllib.request, urllib.error, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
RD = sys.argv[1]; FEE = 0.001
TH = {"СВІНГ": (2.973, 1.379), "ПРОБІЙ": (2.896, 1.241)}
TPR = {"СВІНГ": 6.0, "ПРОБІЙ": 2.0}; HOLD = {"СВІНГ": 240, "ПРОБІЙ": 72}
X = pd.concat([pd.read_csv(f"{RD}/{f}") for f in sorted(os.listdir(RD)) if ".csv" in f], ignore_index=True)
X = X[X.strat.isin(list(TH)) & (X.ts >= 1638316800 + 2 * 86400)].drop_duplicates(["sym", "strat", "ts", "side"]).reset_index(drop=True)
print(f"угод: {len(X)} · " + ", ".join(f"{k} {v}" for k, v in X.strat.value_counts().items()), flush=True)


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
    return None


def kl(j):
    s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"); out = []
    if raw:
        z = zipfile.ZipFile(io.BytesIO(raw))
        for ln in z.read(z.namelist()[0]).decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 1000, float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out


def met(j):
    s, d = j; raw = get(f"https://data.binance.vision/data/futures/um/daily/metrics/{s}/{s}-metrics-{d}.zip"); out = []
    if raw:
        z = zipfile.ZipFile(io.BytesIO(raw))
        for ln in z.read(z.namelist()[0]).decode().splitlines()[1:]:
            p = ln.split(",")
            try: out.append((int(dt.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()), float(p[6] or "nan")))
            except Exception: pass
    return s, out


months = set(); days = set()
for s, ts, st in zip(X.sym, X.ts, X.strat):
    for h in range(0, HOLD[st] + 24, 24):
        d = dt.datetime.fromtimestamp(ts + 3600 * h, dt.timezone.utc); months.add((s, d.strftime("%Y-%m"))); days.add((s, d.strftime("%Y-%m-%d")))
print(f"місяців свічок: {len(months)} · днів metrics: {len(days)}", flush=True)
K = {}; M = {}
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, sorted(months)): K.setdefault(s, []).extend(r)
    print("свічки готові", flush=True)
    for s, r in ex.map(met, sorted(days)): M.setdefault(s, []).extend(r)
print("metrics готові", flush=True)
K = {s: np.array(sorted(set(r)), dtype=float) for s, r in K.items() if r}
M = {s: np.array(sorted(set(r)), dtype=float) for s, r in M.items() if r}


def sim(H, L, C, i0, i1, sd, e, sl, tp, risk=None):
    """Від бару i0 (включно) до i1 (невключно): результат у R відносно risk (типово |e − sl|), вхід за ціною e. Стоп першим."""
    risk = sd * (e - sl) if risk is None else risk
    for j in range(i0, i1):
        if (L[j] <= sl) if sd > 0 else (H[j] >= sl): return sd * (sl - e) / risk
        if (H[j] >= tp) if sd > 0 else (L[j] <= tp): return sd * (tp - e) / risk
    return sd * (C[i1 - 1] - e) / risk if i1 > i0 else 0.0


rows = []; ADD = []; RNG = np.random.default_rng(7)
for r in X.itertuples(index=False):
    k = K.get(r.sym); m = M.get(r.sym)
    if k is None or m is None: continue
    t = k[:, 0]; H, L, C = k[:, 1], k[:, 2], k[:, 3]; sd = int(r.side)
    i0 = int(np.searchsorted(t, r.ts))                                   # перша година ПІСЛЯ сигналу (open_time = ts)
    if i0 < 1 or i0 + HOLD[r.strat] > len(t) or abs(t[i0] - r.ts) > 60: continue
    e = C[i0 - 1]; risk = e * r.rp; sl = e - sd * risk; tp = e + sd * TPR[r.strat] * risk; i1 = i0 + HOLD[r.strat]
    # кінець угоди на годинках (для пошуку події, поки угода жива)
    end = i1
    for j in range(i0, i1):
        if ((L[j] <= sl) if sd > 0 else (H[j] >= sl)) or ((H[j] >= tp) if sd > 0 else (L[j] <= tp)): end = j; break
    A0 = sim(H, L, C, i0, i1, sd, e, sl, tp)
    hi, lo = TH[r.strat]; ev = {}
    mt, mv = m[:, 0], m[:, 1]
    for j in range(i0, end):                                              # подія на закритті години j (час t[j] + 3600)
        q = int(np.searchsorted(mt, t[j] + 3600, side="right")) - 1
        if q < 0 or t[j] + 3600 - mt[q] > 900 or not mv[q] == mv[q]: continue
        v = mv[q]
        w = (v > hi) if sd > 0 else (v < lo); a = (v < lo) if sd > 0 else (v > hi)
        if w and "за" not in ev: ev["за"] = j
        if a and "проти" not in ev: ev["проти"] = j
        if len(ev) == 2: break
    for kind in ("за", "проти"):
        j = ev.get(kind)
        if j is None: rows.append((r.strat, r.year, kind, 0, A0, np.nan, np.nan, np.nan, np.nan, r.rp, np.nan, np.nan, np.nan)); continue
        p = C[j]; rB = sd * (p - e) / risk
        rest = sim(H, L, C, j + 1, i1, sd, e, sl, tp)                        # A з моменту події = rest
        be = sim(H, L, C, j + 1, i1, sd, e, e, tp, risk) if sd * (p - e) > 0 else rest     # стоп у вхід (лише коли в плюсі; інакше без змін)
        add_risk = sd * (p - sl); rE = sim(H, L, C, j + 1, i1, sd, p, sl, tp) if add_risk > 0 and sd * (tp - p) > 0 else np.nan
        jr = int(RNG.integers(i0, end)) if end > i0 else j; pr = C[jr]; ar = sd * (pr - sl)
        rR = sim(H, L, C, jr + 1, i1, sd, pr, sl, tp) if ar > 0 and sd * (tp - pr) > 0 else np.nan
        rows.append((r.strat, r.year, kind, 1, rest, rB, 0.5 * rB + 0.5 * rest, 0.5 * rB + 0.5 * be, rE, r.rp, add_risk / p if add_risk > 0 else np.nan, rR, ar / pr if ar > 0 else np.nan))
        if kind == "проти" and r.strat == "СВІНГ" and rE == rE:                  # 11.12.2026: докупівлі для перерахунку на портфель $4000 (all_lab v43)
            jx = i1 - 1
            for q_ in range(j + 1, i1):
                if ((L[q_] <= sl) if sd > 0 else (H[q_] >= sl)) or ((H[q_] >= tp) if sd > 0 else (L[q_] <= tp)): jx = q_; break
            ADD.append((r.sym, sd, int(r.ts), int(t[j] + 3600), int(t[jx] + 3600), 10 * (rE - FEE / (add_risk / p))))
D = pd.DataFrame(rows, columns=["strat", "year", "kind", "ev", "A", "B", "C", "D", "E", "rp", "rp2", "Rr", "rp3"])
pd.DataFrame(ADD, columns=["sym", "side", "ts", "t_add", "t_out", "u"]).to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "crowd_add.csv.gz"), index=False)
for c in ("A", "B", "C", "D"): D["u" + c] = 10 * (D[c] - FEE / D.rp)
D["uE"] = D.uA + 10 * (D.E - FEE / D.rp2); D["add"] = 10 * (D.E - FEE / D.rp2); D["addR"] = 10 * (D.Rr - FEE / D.rp3)
print("\nВІДКРИТИЙ СВІНГ / ПРОБІЙ І НАТОВП. $ на угоду з подією при ризику $10, комісія 0,10%. Роки — лише з n ≥ 50.")
NM = {"uA": "A тримати як є", "uB": "B закрити все", "uC": "C закрити половину", "uD": "D половину закрити, решта без ризику", "uE": "E докупити ще $10 ризику"}
for strat in ("СВІНГ", "ПРОБІЙ"):
    for kind in ("за", "проти"):
        Z = D[(D.strat == strat) & (D.kind == kind)]; ys = [y for y in sorted(Z.year.unique()) if ((Z.year == y) & (Z.ev == 1)).sum() >= 50]
        Ev = Z[Z.ev == 1]; No = Z[Z.ev == 0]
        print(f"\n######## {strat} · натовп дуже {kind} нас під час угоди: подія в {len(Ev)} угодах з {len(Z)} ({100*len(Ev)/max(len(Z),1):.0f}%)")
        print(f"  угоди БЕЗ події (тримання): ${No.uA.mean():+.2f} на угоду · по роках: " + " | ".join(f"{y}: {No[No.year == y].uA.mean():+.2f}" for y in sorted(No.year.unique())))
        if len(Ev) < 50: print("  замало"); continue
        base = [Ev[Ev.year == y].uA.mean() for y in ys]
        for c in ("uA", "uB", "uC", "uD", "uE"):
            x = Ev[c].dropna(); by = [Ev[Ev.year == y][c].dropna().mean() for y in ys]
            tag = "   <<< КРАЩЕ за «тримати» в кожному році" if c != "uA" and ys and all(a > b for a, b in zip(by, base)) else ""
            print(f"  {NM[c]:40s} ${x.mean():+.2f} · по роках: " + " | ".join(f"{y}: {v:+.2f}" for y, v in zip(ys, by)) + tag)
        a1 = [Ev[Ev.year == y]["add"].dropna().mean() for y in ys]; a2 = [Ev[Ev.year == y]["addR"].dropna().mean() for y in ys]
        tag = "   <<< ДОКУПІВЛЯ ПІСЛЯ ПОДІЇ КРАЩА ЗА ВИПАДКОВУ в кожному році" if ys and all(a > b for a, b in zip(a1, a2)) else ""
        print(f"  сама докупівля після події: ${Ev['add'].mean():+.2f} · у випадкову годину (контроль): ${Ev['addR'].mean():+.2f} · по роках: " + " | ".join(f"{y}: {a:+.2f} / {b:+.2f}" for y, a, b in zip(ys, a1, a2)) + tag)
