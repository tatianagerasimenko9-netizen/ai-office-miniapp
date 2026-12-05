"""READ-ONLY. «ЯКБИ БОТ ТОРГУВАВ І ІНТРАДЕЙ» (05.12.2026, власниця: «порахуй так само, якби він торгував і інтрадей ці останні роки»). Записано ДО запуску. ГІПОТЕЗА про поведінку бота.
Як bot_sim.py (журнал DE): рахунок $4 000, ризик $10, плече 5, пропуск сигналу, якщо не вистачає застави; комісія 0,10%, funding Binance, гірше виконання +0,05% (+0,05% на стопах).
ІНТРАДЕЙ: td_signals.py (12 монет, 2024–2026; вхід M15, стоп за 8 свічками − 0,1 ATR, ціль 3R, до 48 год), результат на 15-хвилинках, стоп першим; одна позиція ІНТРАДЕЙ на монету.
  Живі «тихі» фільтри (BTC проти, пачка, натовп) тут НЕ застосовані — бот бере всі сигнали моделі.
ПЕРІОД: 2024-01 … 2026-11 (є і СВІНГ, і ІНТРАДЕЙ). Варіанти: СВІНГ усі · ІНТРАДЕЙ · СВІНГ + ІНТРАДЕЙ · СВІНГ спокійні + ІНТРАДЕЙ.
Падіння — за закритими угодами (наживо глибше).
Використання: bot_sim2.py CANDLES_DIR TD_SIG SW_TRADES FUNDING_DIR OUT_JSON"""
import sys, os, json, numpy as np, pandas as pd
CD, SIG, SWF, FD, OUT = sys.argv[1:6]; LEV = 5.0; START = 4000.0; FEE = 0.001; W48 = 192; T0 = pd.Timestamp("2024-01-01").timestamp()
F = {}
for f in os.listdir(FD):
    d = pd.read_csv(f"{FD}/{f}"); F[f[:-4]] = (d.calc_time.to_numpy() / 1000.0, np.cumsum(d.last_funding_rate.to_numpy()))
def fund(sym, side, a_, b_, rp):
    if sym not in F: return 0.0
    t, cs = F[sym]; a = np.searchsorted(t, a_, side="right"); b = np.searchsorted(t, b_, side="right")
    return -side * ((cs[b - 1] if b > 0 else 0.0) - (cs[a - 1] if a > 0 else 0.0)) / rp
slip = lambda how, rp: (0.0005 + (0.0005 if how == "sl" else 0.0)) / rp
# СВІНГ
sw = pd.read_csv(SWF); sw["t_in"] = sw.ts + 14400; sw["t_out"] = sw.t_in + sw.hold * 14400
sw["usd"] = [10 * (r.r + fund(r.sym, r.side, r.t_in, r.t_out, r.risk_pct) - slip("sl" if r.why == "SL" else "x", r.risk_pct)) for r in sw.itertuples()]
sw["pos"] = 10 / sw.risk_pct; sw["src"] = "СВІНГ"; sw = sw[sw.t_in >= T0]
# ІНТРАДЕЙ
TD = pd.read_csv(SIG); rows = []
for sym, G in TD.groupby("sym"):
    try: d = pd.read_csv(f"{CD}/{sym}/15m.csv", usecols=["open_time", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float) / (1000 if d.open_time.max() > 1e11 else 1); H, L, C = (d[k].to_numpy(float) for k in ("high", "low", "close")); busy = 0.0
    for q in G.sort_values("ts").itertuples(index=False):
        if q.ts < busy: continue
        i0 = int(np.searchsorted(t, q.ts))
        if i0 >= len(t) - 2 or abs(t[i0] - q.ts) > 900: continue
        sd = int(q.side); risk = sd * (q.e - q.sl); rp = risk / q.e; R = None; j = i0
        for j in range(i0, min(len(C), i0 + W48)):
            if (L[j] <= q.sl) if sd > 0 else (H[j] >= q.sl): R, how = -1.0, "sl"; break
            if (H[j] >= q.tp) if sd > 0 else (L[j] <= q.tp): R, how = sd * (q.tp - q.e) / risk, "tp"; break
        if R is None: R, how = sd * (C[j] - q.e) / risk, "time"
        te = t[j] + 900; busy = te
        rows.append(dict(sym=sym, t_in=q.ts, t_out=te, usd=10 * (R - FEE / rp + fund(sym, sd, q.ts, te, rp) - slip(how, rp)), pos=10 / rp, src="ІНТРАДЕЙ", atr_pct=0.0))
td = pd.DataFrame(rows); td = td[td.t_in >= T0]
print(f"ІНТРАДЕЙ: {len(td)} угод, ${td.usd.mean():+.2f} на угоду, по роках " + str(td.usd.groupby(pd.to_datetime(td.t_in, unit='s').dt.year).agg(['count', 'mean', 'sum']).round(2).to_dict('index')))


def bot(g):
    g = g.sort_values("t_in"); bal = START; opn = []; took = []; skip = 0; mxm = 0.0; ev = [(T0, START)]
    for r in g.itertuples():
        for o in sorted([o for o in opn if o[0] <= r.t_in]): bal += o[1]; ev.append((o[0], bal))
        opn = [o for o in opn if o[0] > r.t_in]; used = sum(o[2] for o in opn) / LEV
        if used + r.pos / LEV > bal: skip += 1; continue
        opn.append((r.t_out, r.usd, r.pos)); took.append(r.Index); mxm = max(mxm, (used + r.pos / LEV) / bal)
    for o in sorted(opn): bal += o[1]; ev.append((o[0], bal))
    e = pd.Series([b for _, b in ev], index=pd.to_datetime([t for t, _ in ev], unit="s")).groupby(level=0).last().resample("1D").last().ffill()
    T = g.loc[took]; mo = pd.to_datetime(T.t_out, unit="s").dt.to_period("M"); m = T.usd.groupby(mo).sum(); m = m.reindex(pd.period_range("2024-01", m.index.max(), freq="M"), fill_value=0.0)
    return dict(final=round(bal), took=len(took), skip=skip, per=round(T.usd.mean(), 2), month=round(m.mean()), worst=round(m.min()), neg=round(100 * (m < 0).mean()),
                dd=round((e - e.cummax()).min()), ddp=round(100 * ((e - e.cummax()) / e.cummax()).min()), mxm=round(100 * mxm), n_month=round(len(took) / len(m)),
                eq=[[str(i.date()), round(v)] for i, v in e.items()], months=[[str(p), round(v)] for p, v in m.items()],
                by_src={k: round(v) for k, v in T.groupby("src").usd.sum().items()}, years={str(y): round(v) for y, v in T.usd.groupby(pd.to_datetime(T.t_out, unit="s").dt.year).sum().items()})


cols = ["sym", "t_in", "t_out", "usd", "pos", "src", "atr_pct"]; S = sw[cols]; Tq = td[cols]; R = {}
for k, g in (("СВІНГ усі", S), ("ІНТРАДЕЙ", Tq), ("СВІНГ усі + ІНТРАДЕЙ", pd.concat([S, Tq], ignore_index=True)), ("СВІНГ спокійні", S[S.atr_pct < 0.023]),
             ("СВІНГ спокійні + ІНТРАДЕЙ", pd.concat([S[S.atr_pct < 0.023], Tq], ignore_index=True))):
    x = bot(g.reset_index(drop=True)); R[k] = x
    print(f"{k:28s}: $4 000 → ${x['final']:,} · угод {x['took']} ({x['n_month']}/міс; пропущено через заставу {x['skip']}) · ${x['per']:+.2f}/угоду · ${x['month']:+}/міс · найгірший місяць ${x['worst']:+} · "
          f"мінусових {x['neg']}% · падіння ${x['dd']:+} ({x['ddp']}%) · застава до {x['mxm']}% · по роках {x['years']} · з чого {x['by_src']}")
json.dump(R, open(OUT, "w"), ensure_ascii=False)
