"""READ-ONLY. ЧОМУ БУВАЮТЬ МІНУСОВІ МІСЯЦІ І ПРОСАДКИ СВІНГ (05.12.2026, власниця: «що сталося в ті місяці — зміна тренду, боковик, череда невдалих угод? чи це підряд усі мінуси?»).
Записано ДО запуску. Опис історії, не нове правило.
УГОДИ: swmfe_trades.csv (СВІНГ, 42 монети, 2022-02…2026-11), $ як у bot_sim.py (комісія, funding, гірше виконання), дата — день виходу.
РИНОК: денні свічки BTCUSDT (Binance). Для місяця: зміна BTC за місяць; «прямота руху» ER = |зміна за місяць| / сума денних |змін| (0 = пиляло туди-сюди, 1 = рівно в один бік);
  тип місяця: ТРЕНД ВГОРУ / ТРЕНД ВНИЗ (|зміна| ≥ 8% і ER ≥ 0,25), БОКОВИК (|зміна| < 8% або ER < 0,15), інакше ХИТАННЯ; РОЗВОРОТ — напрям місяця протилежний напряму попередніх 60 днів (обидва ≥ 8%).
ЩО ПОКАЗУЄМО: 1) кожен мінусовий місяць: $, угод, частка виграшних, LONG $ / SHORT $, BTC, тип; 2) $ на угоду за типом місяця (для LONG і SHORT окремо) — ПІСЛЯ факту;
  3) те саме, але тип ринку за ОСТАННІ 30 днів ДО входу (це можна знати заздалегідь) — по роках; «ВАРТО ВРАХОВУВАТИ» = гірше за середнє в кожному році (n ≥ 100) і t ≤ −2;
  4) просадки > $500 (рахунок «усі сигнали» за закритими угодами): початок, дно, відновлення, тривалість, угод, виграшних %, найдовша серія мінусів підряд, LONG/SHORT $, що робив BTC.
Використання: sw_months_lab.py SW_TRADES FUNDING_DIR"""
import io, os, sys, zipfile, urllib.request, time, datetime as dt
import numpy as np, pandas as pd
sw = pd.read_csv(sys.argv[1]).sort_values("ts").reset_index(drop=True); FD = sys.argv[2]
sw["t_in"] = sw.ts + 14400; sw["t_out"] = sw.t_in + sw.hold * 14400; F = {}
for s in sw.sym.unique():
    p = f"{FD}/{s}.csv"
    if os.path.exists(p): d = pd.read_csv(p); F[s] = (d.calc_time.to_numpy() / 1000.0, np.cumsum(d.last_funding_rate.to_numpy()))
def fund(r):
    if r.sym not in F: return 0.0
    t, cs = F[r.sym]; a = np.searchsorted(t, r.t_in, side="right"); b = np.searchsorted(t, r.t_out, side="right")
    return -r.side * ((cs[b - 1] if b > 0 else 0.0) - (cs[a - 1] if a > 0 else 0.0)) / r.risk_pct
sw["usd"] = 10 * (sw.r + np.array([fund(r) for r in sw.itertuples()]) - (0.0005 + np.where(sw.why == "SL", 0.0005, 0.0)) / sw.risk_pct)
sw["d_out"] = pd.to_datetime(sw.t_out, unit="s").dt.normalize(); sw["d_in"] = pd.to_datetime(sw.t_in, unit="s").dt.normalize(); sw["m"] = sw.d_out.dt.to_period("M")
rows = []; d = dt.date(2021, 9, 1)
while d <= dt.date(2026, 11, 1):
    for k in range(5):
        try:
            raw = urllib.request.urlopen(f"https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-{d:%Y-%m}.zip", timeout=60).read(); break
        except Exception: raw = None; time.sleep(2)
    if raw:
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"BTCUSDT-1d-{d:%Y-%m}.csv").decode().splitlines():
            p = ln.split(",")
            try: rows.append((pd.Timestamp(int(p[0]), unit="ms"), float(p[4])))
            except Exception: pass
    d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
B = pd.Series(dict(rows)).sort_index(); B = B[~B.index.duplicated()]
def regime(c):
    if len(c) < 10: return "—", np.nan, np.nan
    ch = c.iloc[-1] / c.iloc[0] - 1; er = abs(np.log(c.iloc[-1] / c.iloc[0])) / max(1e-9, np.abs(np.diff(np.log(c.to_numpy()))).sum())
    if abs(ch) >= 0.08 and er >= 0.25: k = "ТРЕНД ВГОРУ" if ch > 0 else "ТРЕНД ВНИЗ"
    elif abs(ch) < 0.08 or er < 0.15: k = "БОКОВИК"
    else: k = "ХИТАННЯ"
    return k, ch, er
M = {}
for m in pd.period_range(sw.m.min(), sw.m.max(), freq="M"):
    c = B[(B.index >= m.start_time.normalize() - pd.Timedelta(days=1)) & (B.index <= m.end_time)]; k, ch, er = regime(c)
    pv = B[(B.index >= m.start_time - pd.Timedelta(days=60)) & (B.index < m.start_time)]; pch = pv.iloc[-1] / pv.iloc[0] - 1 if len(pv) > 10 else 0
    rev = abs(ch) >= 0.08 and abs(pch) >= 0.08 and np.sign(ch) != np.sign(pch)
    M[m] = dict(k=k, ch=ch, er=er, pch=pch, rev=rev)
sw["mk"] = sw.m.map(lambda m: M[m]["k"])
G = sw.groupby("m"); P = G.usd.sum()
print(f"СВІНГ {len(sw)} угод, {sw.m.min()}…{sw.m.max()}; $10 ризику; витрати враховано. Місяців {len(P)}, мінусових {int((P < 0).sum())}.")
print("\n1) МІНУСОВІ МІСЯЦІ (від найгіршого): $ · угод · виграшних % · LONG $ / SHORT $ · BTC за місяць · прямота · тип · BTC за 60 днів до")
for m in P[P < 0].sort_values().index:
    g = G.get_group(m); x = M[m]
    print(f"  {m}: {P[m]:+6.0f} · {len(g):3d} · {100*(g.usd > 0).mean():3.0f}% · LONG {g[g.side > 0].usd.sum():+5.0f} ({(g.side > 0).sum()}) / SHORT {g[g.side < 0].usd.sum():+5.0f} ({(g.side < 0).sum()}) · BTC {100*x['ch']:+5.1f}% · {x['er']:.2f} · {x['k']}{' · РОЗВОРОТ' if x['rev'] else ''} · до {100*x['pch']:+.0f}%")
print("\n   плюсові місяці для порівняння: виграшних у середньому " + f"{100*np.mean([(G.get_group(m).usd > 0).mean() for m in P[P > 0].index]):.0f}%, мінусові — {100*np.mean([(G.get_group(m).usd > 0).mean() for m in P[P < 0].index]):.0f}%")
print("\n2) $ НА УГОДУ ЗА ТИПОМ МІСЯЦЯ (після факту; угоди за днем виходу): усі · LONG · SHORT · місяців")
for k in ("ТРЕНД ВГОРУ", "ТРЕНД ВНИЗ", "БОКОВИК", "ХИТАННЯ"):
    z = sw[sw.mk == k]
    if len(z): print(f"  {k:12s}: {z.usd.mean():+.2f} ({len(z)}) · LONG {z[z.side > 0].usd.mean():+.2f} · SHORT {z[z.side < 0].usd.mean():+.2f} · місяців {sum(1 for v in M.values() if v['k'] == k)}, з них мінусових {sum(1 for m, v in M.items() if v['k'] == k and P.get(m, 0) < 0)}")
z = sw[sw.m.map(lambda m: M[m]["rev"])]; print(f"  РОЗВОРОТ (BTC пішов проти попередніх 60 днів): {z.usd.mean():+.2f} ({len(z)}) · місяців {sum(1 for v in M.values() if v['rev'])}, мінусових {sum(1 for m, v in M.items() if v['rev'] and P.get(m, 0) < 0)}")
print("\n3) ТИП РИНКУ ЗА 30 ДНІВ ДО ВХОДУ (можна знати заздалегідь): $ на угоду по роках · різниця з усіма (t)")
pre = {}
for dd_ in sw.d_in.unique():
    c = B[(B.index >= dd_ - pd.Timedelta(days=30)) & (B.index <= dd_)]; pre[dd_] = regime(c)[0]
sw["pk"] = sw.d_in.map(pre); avg = sw.usd.mean(); found = []
for k in ("ТРЕНД ВГОРУ", "ТРЕНД ВНИЗ", "БОКОВИК", "ХИТАННЯ"):
    for sd, nm in ((1, "LONG"), (-1, "SHORT"), (0, "усі")):
        z = sw[(sw.pk == k) & ((sw.side == sd) if sd else True)]
        if len(z) < 100: continue
        ys = [y for y in sorted(z.y.unique()) if (z.y == y).sum() >= 100]; by = [z[z.y == y].usd.mean() - sw[(sw.y == y) & ((sw.side == sd) if sd else True)].usd.mean() for y in ys]
        rest = sw[(sw.pk != k) & ((sw.side == sd) if sd else True)]; tt = (z.usd.mean() - rest.usd.mean()) / np.sqrt(z.usd.var() / len(z) + rest.usd.var() / len(rest))
        bad = len(ys) >= 3 and tt <= -2 and all(b < 0 for b in by); found += [f"{k} {nm}"] if bad else []
        print(f"  {k:12s} {nm:5s}: {z.usd.mean():+.2f} ({len(z)}) проти решти {rest.usd.mean():+.2f} (t={tt:+.1f}) · різниця по роках " + " ".join(f"{y}:{b:+.2f}" for y, b in zip(ys, by)) + ("   <<< ВАРТО ВРАХОВУВАТИ" if bad else ""))
print("  ВАРТО ВРАХОВУВАТИ: " + ("; ".join(found) if found else "НІЧОГО"))
print("\n4) ПРОСАДКИ > $500 (усі сигнали, рахунок за закритими угодами)")
day = sw.groupby("d_out").usd.sum(); eq = day.cumsum(); i = 0; idx = list(eq.index); peak_v = eq.iloc[0]; peak_d = idx[0]; eps = []; low_v = peak_v; low_d = peak_d
for dd_, v in eq.items():
    if v >= peak_v:
        if peak_v - low_v > 500: eps.append((peak_d, low_d, dd_, peak_v - low_v))
        peak_v, peak_d, low_v, low_d = v, dd_, v, dd_
    elif v < low_v: low_v, low_d = v, dd_
if peak_v - low_v > 500: eps.append((peak_d, low_d, None, peak_v - low_v))
for a, b, c, depth in eps:
    g = sw[(sw.d_out > a) & (sw.d_out <= b)].sort_values("t_out"); s = (g.usd < 0).astype(int).to_numpy(); run = mx = 0
    for v in s: run = run + 1 if v else 0; mx = max(mx, run)
    ba = B[(B.index >= a) & (B.index <= b)]; k, ch, er = regime(ba)
    print(f"  {a:%d.%m.%Y} → дно {b:%d.%m.%Y} ({(b - a).days} дн.) → {'відновлено ' + format(c, '%d.%m.%Y') + f' (ще {(c - b).days} дн.)' if c is not None else 'ще не відновлено'}: −${depth:.0f} · угод {len(g)}, виграшних {100*(g.usd > 0).mean():.0f}% · "
          f"найдовша серія мінусів підряд {mx} · LONG {g[g.side > 0].usd.sum():+.0f} ({(g.side > 0).sum()}) / SHORT {g[g.side < 0].usd.sum():+.0f} ({(g.side < 0).sum()}) · BTC {100*ch:+.0f}%, прямота {er:.2f} ({k})")
s = (sw.sort_values("t_out").usd < 0).astype(int).to_numpy(); run = mx = 0
for v in s: run = run + 1 if v else 0; mx = max(mx, run)
print(f"\nЗагалом: виграшних угод {100*(sw.usd > 0).mean():.0f}%, найдовша серія мінусів підряд за всю історію {mx} (угоди по черзі закриття).")
