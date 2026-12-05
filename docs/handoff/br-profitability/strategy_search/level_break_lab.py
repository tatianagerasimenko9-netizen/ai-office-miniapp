"""READ-ONLY. СИЛА РІВНЯ В МИНУЛОМУ І ЩО БУВАЄ ПІСЛЯ ПРОБОЮ (05.12.2026, власниця: «дивись не лише на рівні, а на сильні рівні в минулому — що біля них відбувалось;
уся історія розгортається біля оновлення мінімумів і максимумів; якщо немає дна — цим треба користуватися»). Записано ДО запуску. ГІПОТЕЗА.
ДАНІ: денні свічки Binance USDT-M, 42 монети СВІНГ, з 2020 (BTC з 2019-09). Рівні — office_day_levels.find_levels (як на картці «Біткоїн зараз»; до 800 днів) ПЛЮС мінімуми й
  максимуми КОЖНОГО минулого календарного року (вага «рік»). Сила рівня в минулому: кількість разів, коли ціна торкалась зони (у межах 1%) і відходила від неї на ≥ 5%
  у протилежний бік протягом 10 днів («відбій»), до дня події.
ПОДІЇ (на денному закритті, кожна зона — раз на 30 днів):
  П1 ПРОБІЙ ВНИЗ: учора закриття вище нижньої межі зони, сьогодні нижче на ≥ 1%. П2 ПРОБІЙ ВГОРУ — дзеркально.
  В1 ВІДБІЙ ВІД ПІДЛОГИ: мінімум дня в зоні, закриття вище зони. В2 ВІДБІЙ ВІД СТЕЛІ — дзеркально.
ЩО МІРЯЄМО: через 10 / 30 / 60 днів — зміна ціни в бік події; частка, коли ціна дійшла до НАСТУПНОГО сильного рівня в бік руху до повернення за пробитий рівень;
  частка «хибних» (за 10 днів закриття знову по той бік рівня). Розбивка: сила рівня (відбоїв 0 / 1–2 / 3+), рівень = мінімум/максимум минулого року чи ні, BTC окремо.
  «Звичайно» — середня зміна ціни за той самий строк для всіх днів (той самий бік).
СВІНГ ПІСЛЯ ПРОБОЮ: угоди swmfe_trades, у яких BTC протягом 30 днів до входу пробив вниз (вгору) сильний рівень і ще не повернувся за нього: LONG / SHORT — $ на угоду,
  частка виграшних, рахунок «як є / не брати / лише в бік пробою»; чесна перевірка зсувом стану в часі, поріг 0,05 ÷ 4.
Використання: level_break_lab.py SW_TRADES"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../..")))
import office_day_levels as ol
SW = pd.read_csv(sys.argv[1]); SYMS = sorted(set(SW.sym) | {"BTCUSDT"}); pr = lambda *a: print(*a, flush=True)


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
            try: out.append((int(p[0]) // 86400000, float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out
jobs = [(s, f"{y}-{m:02d}") for s in SYMS for y in range(2019, 2027) for m in range(1, 13) if (2019, 9) <= (y, m) <= (2026, 11)]
DD = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(int(os.environ["RF_FAKE"]))
    for s in SYMS: c = 100 * np.exp(np.cumsum(rg.normal(0, 0.035, 2600))); DD[s] = np.c_[np.arange(18140, 18140 + 2600), c * 1.02, c * 0.98, c]
else:
    tmp = {}
    with ThreadPoolExecutor(32) as ex:
        for s, r in ex.map(kl, jobs): tmp.setdefault(s, []).extend(r)
    DD = {s: np.array(sorted(set(v))) for s, v in tmp.items() if len(v) > 400}
pr(f"денні свічки: {len(DD)} монет")


def zones_at(a, k):
    """Сильні зони на день k (за закритими днями до k): office find_levels + мінімуми/максимуми кожного минулого року."""
    days = [{"t": float(d) * 86400, "o": c, "h": h, "l": l, "c": c} for d, h, l, c in a[max(0, k - 800):k]]
    try: zs = [z for z in ol.find_levels(days) if z["touch"] >= 10 or z["w"] >= 3]
    except Exception: zs = []
    yrs = pd.to_datetime(a[:k, 0] * 86400, unit="s").year; cur = yrs[-1]
    for y in sorted(set(yrs)):
        if y >= cur: continue
        m = yrs == y
        if m.sum() < 100: continue
        lo, hi = a[:k][m, 2].min(), a[:k][m, 1].max(); zs += [{"lo": lo, "hi": lo, "w": 3, "year": True}, {"lo": hi, "hi": hi, "w": 3, "year": True}]
    return sorted(zs, key=lambda z: z["lo"])


def strength(a, k, p):
    """Скільки разів до дня k ціна торкалась рівня p (±1%) і за 10 днів відходила на ≥ 5% у протилежний бік (відбій)."""
    h, l, c = a[:k, 1], a[:k, 2], a[:k, 3]; n = 0; last = -99
    for j in np.nonzero((l <= p * 1.01) & (h >= p * 0.99))[0]:
        if j - last < 10 or j + 10 >= k: continue
        if c[j] >= p and h[j + 1:j + 11].max() >= p * 1.05: n += 1; last = j
        elif c[j] < p and l[j + 1:j + 11].min() <= p * 0.95: n += 1; last = j
    return n


EV = []; BRK = {}   # BRK[sym] = масив днів, де BTC «нижче пробитого рівня» (−1) / «вище пробитого» (+1)
for s, a in DD.items():
    d, h, l, c = a[:, 0].astype(int), a[:, 1], a[:, 2], a[:, 3]; n = len(c); last = {}; state = np.zeros(n); f = {}
    for H in (10, 30, 60): f[H] = np.r_[c[H:] / c[:-H] - 1, np.full(H, np.nan)]
    for k in range(400, n - 1, 1):
        zs = zones_at(a, k) if (k % 5 == 0 or k == 400) else zs
        for z in zs:
            p = z["lo"]; key = round(p, 6)
            if k - last.get(key, -99) < 30: continue
            below = [y["lo"] for y in zs if y["lo"] < p * 0.98]; above = [y["lo"] for y in zs if y["lo"] > p * 1.02]
            ev = None
            if c[k - 1] >= p and c[k] < p * 0.99: ev, sd, nxt = "П1 пробій вниз", -1, (max(below) if below else None)
            elif c[k - 1] <= p and c[k] > p * 1.01: ev, sd, nxt = "П2 пробій вгору", 1, (min(above) if above else None)
            elif l[k] <= p * 1.005 and l[k] >= p * 0.97 and c[k] > p * 1.01 and c[k - 1] > p: ev, sd, nxt = "В1 відбій від підлоги", 1, (min(above) if above else None)
            elif h[k] >= p * 0.995 and h[k] <= p * 1.03 and c[k] < p * 0.99 and c[k - 1] < p: ev, sd, nxt = "В2 відбій від стелі", -1, (max(below) if below else None)
            if not ev: continue
            last[key] = k; st = strength(a, k, p); fut = slice(k + 1, min(n, k + 61))
            back = (c[k + 1:k + 11] > p).any() if sd < 0 and ev.startswith("П") else ((c[k + 1:k + 11] < p).any() if ev.startswith("П") else None)
            reach = None
            if nxt is not None:
                hit = np.nonzero((l[fut] <= nxt) if sd < 0 else (h[fut] >= nxt))[0]; ret = np.nonzero((c[fut] > p) if sd < 0 else (c[fut] < p))[0]
                reach = bool(len(hit) and (not len(ret) or hit[0] <= ret[0]))
            EV.append((s, ev, sd, d[k], pd.Timestamp(d[k] * 86400, unit="s").year, st, bool(z.get("year")), f[10][k], f[30][k], f[60][k], back, reach))
            if s == "BTCUSDT" and ev.startswith("П"): state[k:min(n, k + 31)] = sd   # 30 днів після пробою (спрощено; новий пробій перезаписує)
    if s == "BTCUSDT": BRK = pd.Series(state, index=d)
E = pd.DataFrame(EV, columns=["s", "ev", "sd", "d", "y", "st", "yr", "f10", "f30", "f60", "back", "reach"])
BASE = {H: np.concatenate([np.r_[a[H:, 3] / a[:-H, 3] - 1] for a in DD.values()]) for H in (10, 30, 60)}
pr(f"подій: {len(E)}")


def row(lab, z):
    if len(z) < 30: pr(f"  {lab:46s} n={len(z)} — замало"); return
    sd = z.sd.iloc[0]; g = {H: 100 * sd * z[f"f{H}"].mean() for H in (10, 30, 60)}; b = {H: 100 * sd * np.nanmean(BASE[H]) for H in (10, 30, 60)}
    fb = f" · хибних (повернулась за 10 днів) {100*z.back.mean():.0f}%" if z.back.notna().any() else ""
    rc = f" · дійшла до наступного рівня {100*z.reach.dropna().mean():.0f}%" if z.reach.notna().any() else ""
    pr(f"  {lab:46s} n={len(z):5d} · у бік події через 10 дн {g[10]:+.1f}% · 30 дн {g[30]:+.1f}% · 60 дн {g[60]:+.1f}% (звичайно {b[30]:+.1f}% за 30 дн){fb}{rc} · "
       f"30 дн у бік події {100*(sd*z.f30 > 0).mean():.0f}% · по роках 30 дн: " + " ".join(f"{y}:{100*sd*q.f30.mean():+.0f}%" for y, q in z.groupby("y") if len(q) >= 10))


for ev in ("П1 пробій вниз", "П2 пробій вгору", "В1 відбій від підлоги", "В2 відбій від стелі"):
    z = E[E.ev == ev]; pr(f"\n== {ev}")
    row("усі монети", z); row("лише BTC", z[z.s == "BTCUSDT"])
    for lab, m in (("рівень без відбоїв у минулому", z.st == 0), ("1–2 відбої в минулому", z.st.between(1, 2)), ("3+ відбої в минулому (сильний)", z.st >= 3),
                   ("мінімум/максимум минулого року", z.yr), ("не річний рівень", ~z.yr)): row(lab, z[m])

# СВІНГ після пробою BTC
SW["d"] = ((SW.ts + 14400) // 86400).astype(int) - 1; SW["u"] = 10 * (SW.r - (0.0005 + np.where(SW.why == "SL", 0.0005, 0.0)) / SW.risk_pct); SW["t_out"] = SW.ts + 14400 + SW.hold * 14400
if len(BRK):
    D0 = int(BRK.index.min()); NDAY = int(BRK.index.max()) - D0 + 1; BA = BRK.reindex(range(D0, D0 + NDAY)).fillna(0).to_numpy(); DI = SW.d.to_numpy() - D0
    ok = (DI >= 0) & (DI < NDAY); S = SW[ok].reset_index(drop=True); DI = DI[ok]; SD = S.side.to_numpy(); OFFS = np.arange(90, NDAY - 90); PMAX = 0.05 / 4
    def stats(u, t):
        o = np.argsort(t); e = np.cumsum(np.asarray(u)[o]); mo = pd.Series(np.asarray(u)).groupby(pd.to_datetime(np.asarray(t), unit="s").to_period("M")).sum()
        return f"усього ${np.sum(u):+,.0f} · падіння ${(e - np.maximum.accumulate(e)).min():,.0f} · найгірший місяць ${mo.min():+,.0f} · мінусових міс. {100*(mo < 0).mean():.0f}%".replace(",", " ")
    pr(f"\n== СВІНГ, коли BTC протягом 30 днів після пробою сильного рівня (угод {len(S)}; як є: {stats(S.u, S.t_out)} · виграшних {100*(S.u > 0).mean():.0f}%)")
    for lab, st, sd in (("LONG після пробою BTC ВНИЗ", -1, 1), ("SHORT після пробою BTC ВНИЗ", -1, -1), ("LONG після пробою BTC ВГОРУ", 1, 1), ("SHORT після пробою BTC ВГОРУ", 1, -1)):
        mk = lambda o: (BA[(DI + o) % NDAY] == st) & (SD == sd); m = mk(0); a, rest = S[m], S[~m]
        if len(a) < 30: pr(f"  {lab}: n={len(a)} — замало"); continue
        obs = a.u.mean() - rest.u.mean(); sh = np.array([S.u[mk(int(o))].mean() - S.u[~mk(int(o))].mean() for o in OFFS if 30 <= mk(int(o)).sum()])
        pb, pg = (sh <= obs).mean(), (sh >= obs).mean(); ys = [y for y in sorted(a.y.unique()) if (a.y == y).sum() >= 30]; by = [a[a.y == y].u.mean() - rest[rest.y == y].u.mean() for y in ys]
        mark = "   <<< ГІРШЕ — ПІДТВЕРДЖЕНО" if (len(ys) >= 3 and pb <= PMAX and all(x < 0 for x in by)) else ("   <<< КРАЩЕ — ПІДТВЕРДЖЕНО" if (len(ys) >= 3 and pg <= PMAX and all(x > 0 for x in by)) else "")
        pr(f"  {lab:34s} n={len(a):5d} · виграшних {100*(a.u > 0).mean():.0f}% · ${a.u.mean():+.2f} (решта ${rest.u.mean():+.2f}) · випадково гірше {100*pb:.1f}% / краще {100*pg:.1f}% · по роках "
           + " ".join(f"{y}:{x:+.2f}" for y, x in zip(ys, by)) + mark)
        pr(f"     рахунок НЕ БРАТИ ці: {stats(rest.u, rest.t_out)}")
