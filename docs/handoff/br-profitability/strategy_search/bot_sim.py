"""READ-ONLY. «ЯКБИ ТОРГУВАВ БОТ» (05.12.2026, власниця: «зроби на історії, ніби це торгував бот»). Записано ДО запуску. ГІПОТЕЗА про поведінку бота.
БОТ: рахунок $4 000 на Binance USDT-M; бере КОЖЕН сигнал СВІНГ (угоди swmfe_trades.csv, 42 монети, 2022-02…2026-11) у момент сигналу, ризик $10 (позиція = 10 / відстань до стопа),
  SL і TP стоять на біржі; одна позиція на монету (як у даних).
ВИТРАТИ: комісія 0,10% (уже в r), плата за утримання — фактичні ставки Binance (data/funding), гірша ціна виконання +0,05% і ще +0,05% на стопах (як realistic.py).
ГРОШІ НА РАХУНКУ: плече 5 (застава = позиція / 5); якщо вільної застави не вистачає — бот сигнал ПРОПУСКАЄ (так поводиться справжній бот). Рахунок рахується за закритими угодами.
ЗАХИСТ (варіант Б): не більше 10 угод одночасно. ВАРІАНТ «спокійні»: лише монети з ATR < 2,3% (журнал AX).
ПОКАЗУЄМО: рахунок по днях, по місяцях, найбільше падіння, скільки сигналів бот пропустив через заставу/ліміт, найбільша застава як частка рахунку.
ОБМЕЖЕННЯ: незакритий мінус відкритих угод не врахований — справжнє падіння глибше; витрати виконання — припущення.
Використання: bot_sim.py SW_TRADES FUNDING_DIR OUT_JSON"""
import sys, os, json, numpy as np, pandas as pd
sw = pd.read_csv(sys.argv[1]).sort_values("ts").reset_index(drop=True); FD = sys.argv[2]; PER = 14400; LEV = 5.0; START = 4000.0
sw["t_in"] = sw.ts + PER; sw["t_out"] = sw.t_in + sw.hold * PER; F = {}
for s in sw.sym.unique():
    p = f"{FD}/{s}.csv"
    if os.path.exists(p): d = pd.read_csv(p); F[s] = (d.calc_time.to_numpy() / 1000.0, np.cumsum(d.last_funding_rate.to_numpy()))
def fund(r):
    if r.sym not in F: return 0.0
    t, cs = F[r.sym]; a = np.searchsorted(t, r.t_in, side="right"); b = np.searchsorted(t, r.t_out, side="right")
    return -r.side * ((cs[b - 1] if b > 0 else 0.0) - (cs[a - 1] if a > 0 else 0.0)) / r.risk_pct
sw["usd"] = 10 * (sw.r + np.array([fund(r) for r in sw.itertuples()]) - (0.0005 + np.where(sw.why == "SL", 0.0005, 0.0)) / sw.risk_pct)
sw["pos"] = 10 / sw.risk_pct


def bot(g, maxn=None):
    bal = START; opn = []; took = []; skip_m = skip_n = 0; mxm = 0.0; ev = []
    for r in g.itertuples():
        for o in sorted([o for o in opn if o[0] <= r.t_in]): bal += o[1]; ev.append((o[0], bal))
        opn = [o for o in opn if o[0] > r.t_in]
        if maxn and len(opn) >= maxn: skip_n += 1; continue
        used = sum(o[2] for o in opn) / LEV
        if used + r.pos / LEV > bal: skip_m += 1; continue
        opn.append((r.t_out, r.usd, r.pos)); took.append(r.Index); mxm = max(mxm, (used + r.pos / LEV) / bal)
    for o in sorted(opn): bal += o[1]; ev.append((o[0], bal))
    e = pd.Series([b for _, b in ev], index=pd.to_datetime([t for t, _ in ev], unit="s")).resample("1D").last().ffill()
    T = g.loc[took]; m = T.usd.groupby(pd.to_datetime(T.t_out, unit="s").dt.to_period("M")).sum()
    m = m.reindex(pd.period_range(m.index.min(), m.index.max(), freq="M"), fill_value=0.0)
    dd = (e - e.cummax()).min(); ddp = ((e - e.cummax()) / e.cummax()).min()
    return dict(final=round(bal), took=len(took), skip_m=skip_m, skip_n=skip_n, per=round(T.usd.mean(), 2), month=round(m.mean()), worst=round(m.min()), neg=round(100 * (m < 0).mean()),
                dd=round(dd), ddp=round(100 * ddp), mxm=round(100 * mxm), eq=[[str(i.date()), round(v)] for i, v in e.items()], months=[[str(p), round(v)] for p, v in m.items()],
                years={str(y): round(v) for y, v in T.usd.groupby(pd.to_datetime(T.t_out, unit="s").dt.year).sum().items()})


calm = sw[sw.atr_pct < 0.023]; R = {}
for k, g, n in (("усі сигнали", sw, None), ("усі, не більше 10 одночасно", sw, 10), ("спокійні монети", calm, None), ("спокійні, не більше 10 одночасно", calm, 10)):
    x = bot(g, n); R[k] = x
    print(f"{k:34s}: $4 000 → ${x['final']:,} · угод {x['took']} (пропущено: застава {x['skip_m']}, ліміт {x['skip_n']}) · ${x['per']:+.2f}/угоду · ${x['month']:+}/міс · найгірший місяць ${x['worst']:+} · "
          f"мінусових міс. {x['neg']}% · падіння ${x['dd']:+} ({x['ddp']}%) · застава до {x['mxm']}% рахунку · по роках {x['years']}")
json.dump(R, open(sys.argv[3], "w"), ensure_ascii=False)
