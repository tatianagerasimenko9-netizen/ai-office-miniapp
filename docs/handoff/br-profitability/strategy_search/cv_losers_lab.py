"""Чим схожі програшні 💠 ДИВЕРГЕНЦІЇ (питання власниці 20.12.2026). Записано ДО запуску. ГІПОТЕЗА.
Угоди як надсилаються (44 монети, 2022–26, стоп 2 ATR, ціль 6R, 8 діб, комісія 0,25%). Ознаки на момент входу. Кожну ділимо на 5 рівних кошиків за межами з 2022–24.
«Небезпечна зона» = кошик, де в 2022–24 угода в середньому ≤ −$1, а в 2025–26 теж ≤ 0 і гірша за середнє 2025–26. «Добра зона» — дзеркально (≥ середнє + $3 в обох).
Додатково — пачки (≥ 5 сигналів на одній свічці): ознаки BTC для програшних і виграшних пачок."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); FEE = 0.0025
def b4(s):
    d = pd.DataFrame(H[(s, "1h")], columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t").sort_values("t")
    g = d.groupby(d.t // 14400 * 14400).agg(t=("t","first"), o=("o","first"), h=("h","max"), l=("l","min"), c=("c","last"), v=("v","sum"), tb=("tb","sum")).reset_index(drop=True)
    return g
def rsi(x, n=14):
    dd = np.diff(x, prepend=x[0]); up = pd.Series(np.where(dd > 0, dd, 0)).ewm(alpha=1/n, adjust=False).mean(); dn = pd.Series(np.where(dd < 0, -dd, 0)).ewm(alpha=1/n, adjust=False).mean()
    return (100 - 100/(1 + up/dn.replace(0, np.nan))).to_numpy()
BT = b4("BTC"); bt_t = BT.t.to_numpy(); bc = BT.c.to_numpy(); bh = BT.h.to_numpy(); bl = BT.l.to_numpy()
b_rsi = rsi(bc); b_m200 = pd.Series(bc).rolling(200).mean().to_numpy(); b_m50 = pd.Series(bc).rolling(50).mean().to_numpy()
bidx = {int(x): k for k, x in enumerate(bt_t)}
ALLC = {}; rows = []
for (s, tf) in H:
    if tf != "1h": continue
    ALLC[s] = b4(s)
# ширина ринку: частка монет вище MA50 на кожній 4h-свічці
br = pd.concat([pd.Series((g.c > g.c.rolling(50).mean()).astype(float).to_numpy(), index=g.t.to_numpy().astype(np.int64)) for g in ALLC.values()], axis=1).mean(axis=1)
for s, g in ALLC.items():
    t, o, h, l, c, v, tb = (g[k].to_numpy() for k in ("t","o","h","l","c","v","tb")); n = len(c)
    cv = np.cumsum(2*tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
    vm = pd.Series(v).rolling(60).mean().to_numpy(); r_ = rsi(c); hp = [i for i in range(3, n-3) if h[i] == h[i-3:i+4].max()]; busy = -1
    for a_, b_ in zip(hp[:-1], hp[1:]):
        i = b_ + 3
        if not 5 <= b_-a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i+50 >= n or i <= busy or not A[i] > 0 or np.isnan(m2[i]) or not c[i] < m2[i] or i < 60: continue
        k = bidx.get(int(t[i]))
        if k is None or k < 60: continue
        b1 = bc[k]/bc[k-6]-1
        hh = h[b_]/h[a_]-1; cd = (cv[a_]-cv[b_])/(vm[i]+1e-9)
        if b1 > 0.00436 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
        e = o[i+1]; rk = 2*A[i]; r = None
        for j in range(i+1, i+49):
            if h[j] >= e+rk: r = -1.0; break
            if l[j] <= e-6*rk: r = 6.0; break
        if r is None: r = (e-c[i+48])/rk
        busy = i + 48; ts = int(t[i+1]); kv = pd.Timestamp(ts + 7200, unit="s")
        rows.append(dict(s=s, ts=ts, yr=kv.year, u=10*(r - FEE*e/rk),
            година=kv.hour, день=kv.dayofweek, місяць=kv.month,
            btc_1д=100*b1, btc_3д=100*(bc[k]/bc[k-18]-1), btc_7д=100*(bc[k]/bc[k-42]-1), btc_rsi=b_rsi[k], btc_до_MA200=100*(bc[k]/b_m200[k]-1) if b_m200[k] == b_m200[k] else np.nan,
            btc_до_MA50=100*(bc[k]/b_m50[k]-1), btc_від_мін_5д=100*(bc[k]/bl[k-30:k+1].min()-1), btc_від_макс_5д=100*(bc[k]/bh[k-30:k+1].max()-1),
            монета_rsi=r_[i], монета_до_MA200=100*(c[i]/m2[i]-1), монета_3д=100*(c[i]/c[i-18]-1), монета_7д=100*(c[i]/c[i-42]-1), монета_від_мін_5д=100*(c[i]/l[i-30:i+1].min()-1),
            ATR_відс=100*A[i]/c[i], вершина_вища_відс=100*hh, cvd_спад=cd, вхід_від_піку_ATR=(h[b_]-e)/A[i], обсяг_х=v[i]/(vm[i]+1e-9), ширина_ринку=100*br.get(int(t[i]), np.nan)))
R = pd.DataFrame(rows).sort_values("ts").reset_index(drop=True)
R["пачка"] = R.groupby("ts").s.transform("size")
R = R.sort_values("ts"); R["стопів_7д_до"] = [int(((R.ts < x) & (R.ts >= x - 7*86400) & (R.u < -9)).sum()) for x in R.ts]
p1 = R.yr <= 2024; m1, m2_ = R.u[p1].mean(), R.u[~p1].mean()
print(f"угод {len(R)} · середнє 2022–24 ${m1:+.2f} ({p1.sum()}) · 2025–26 ${m2_:+.2f} ({(~p1).sum()})")
feats = [c for c in R.columns if c not in ("s","ts","yr","u")]
bad, good = [], []
for f in feats:
    x = R[f]
    if f in ("година", "день", "місяць"):
        groups = {f"{f}={vv}": x == vv for vv in sorted(x.dropna().unique())}
    else:
        qs = np.nanpercentile(x[p1], [20, 40, 60, 80]); edges = [-np.inf, *qs, np.inf]
        groups = {f"{f} {edges[j]:.3g}…{edges[j+1]:.3g}": (x > edges[j]) & (x <= edges[j+1]) for j in range(5)}
    for nm, m in groups.items():
        a1 = R.u[m & p1]; a2 = R.u[m & ~p1]
        if len(a1) < 40 or len(a2) < 25: continue
        if a1.mean() <= -1 and a2.mean() <= 0 and a2.mean() < m2_: bad.append((nm, len(a1), a1.mean(), len(a2), a2.mean(), 100*(a1 > 0).mean(), 100*(a2 > 0).mean()))
        if a1.mean() >= m1 + 3 and a2.mean() >= m2_ + 3: good.append((nm, len(a1), a1.mean(), len(a2), a2.mean(), 100*(a1 > 0).mean(), 100*(a2 > 0).mean()))
print(f"\nНЕБЕЗПЕЧНІ ЗОНИ (у мінусі і в 2022–24, і в 2025–26): {len(bad)}")
for b_ in sorted(bad, key=lambda z: z[4]): print(f"  {b_[0]}: 2022–24 ${b_[2]:+.2f} ({b_[1]}, у плюсі {b_[5]:.0f}%) | 2025–26 ${b_[4]:+.2f} ({b_[3]}, {b_[6]:.0f}%)")
print(f"\nДОБРІ ЗОНИ (краще за середнє на $3+ в обох періодах): {len(good)}")
for b_ in sorted(good, key=lambda z: -z[4]): print(f"  {b_[0]}: 2022–24 ${b_[2]:+.2f} ({b_[1]}) | 2025–26 ${b_[4]:+.2f} ({b_[3]})")
# пачки ≥5
P = R[R.пачка >= 5].groupby("ts").agg(n=("u","size"), tot=("u","sum"), yr=("yr","first"), btc_1д=("btc_1д","first"), btc_3д=("btc_3д","first"), btc_7д=("btc_7д","first"), btc_rsi=("btc_rsi","first"), btc_до_MA50=("btc_до_MA50","first"), btc_від_мін_5д=("btc_від_мін_5д","first"), ширина=("ширина_ринку","first"), стопів_7д=("стопів_7д_до","first"))
print(f"\nПАЧКИ ≥ 5: {len(P)}; у мінусі {100*(P.tot<0).mean():.0f}%")
for nm, q in (("програшні", P[P.tot < 0]), ("виграшні", P[P.tot >= 0])):
    print(f"  {nm} ({len(q)}): " + " · ".join(f"{c} {q[c].median():.2f}" for c in ("btc_1д","btc_3д","btc_7д","btc_rsi","btc_до_MA50","btc_від_мін_5д","ширина","стопів_7д")))
