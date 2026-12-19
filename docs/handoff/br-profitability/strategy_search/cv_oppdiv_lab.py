"""💠 ДИВЕРГЕНЦІЯ SHORT: що робити, коли після входу на 1h з'являється бичача дивергенція CVD (питання власниці 18.12.2026). ГІПОТЕЗА.
Сигнали як надсилаються (BTC ≤ +0,44%, без слабких/«вигорілих»), 44 монети, 2022–26, стоп +2×ATR(4h), ціль 6R, 8 діб, комісія 0,25%."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); FEE = 0.0025; HB = 192
def bars4(df): return df.groupby(df.t // 14400 * 14400).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum")).reset_index(drop=True)
bt = bars4(pd.DataFrame(H[("BTC", "1h")], columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t")); bd = bt.groupby(bt.t // 86400).c.last()
rows = []
for (s, tf), a in H.items():
    if tf != "1h": continue
    d1 = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    T1, H1, L1, C1, V1, TB1 = (d1[k].to_numpy() for k in ("t","h","l","c","v","tb")); O1 = d1.o.to_numpy(); cv1 = np.cumsum(2*TB1 - V1); n1 = len(C1)
    lp1 = np.array([i for i in range(3, n1-3) if L1[i] == L1[i-3:i+4].min()])
    # бичачі дивергенції 1h: час підтвердження (закриття бару b+3) і сила
    bull = []
    for a_, b_ in zip(lp1[:-1], lp1[1:]):
        if 5 <= b_-a_ <= 60 and L1[b_] < L1[a_] and cv1[b_] > cv1[a_]: bull.append((b_, b_+3))
    bull_conf = np.array([c for _, c in bull]); bull_b = np.array([b for b, _ in bull])
    df = bars4(d1); t, o, h, l, c, v, tb = (df[k].to_numpy() for k in ("t","o","h","l","c","v","tb")); n = len(c)
    cv = np.cumsum(2*tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
    vm = pd.Series(v).rolling(60).mean().to_numpy(); hp = [i for i in range(3, n-3) if h[i] == h[i-3:i+4].max()]; busy = -1
    idx1 = {int(x): k for k, x in enumerate(T1)}
    for a_, b_ in zip(hp[:-1], hp[1:]):
        i = b_ + 3
        if not 5 <= b_-a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i+1 >= n-50 or i <= busy or not A[i] > 0 or np.isnan(m2[i]) or not c[i] < m2[i]: continue
        dd = int(t[i] // 86400)
        try: b1 = bd.loc[dd] / bd.loc[dd-1] - 1
        except KeyError: continue
        hh = h[b_]/h[a_]-1; cd = (cv[a_]-cv[b_])/(vm[i]+1e-9)
        if b1 > 0.00436 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
        k0 = idx1.get(int(t[i+1]))
        if k0 is None or k0+HB >= n1: continue
        e = O1[k0]; rk = 2*A[i]; sl = e+rk; tp = e-6*rk; fee = FEE*e/rk
        # базова угода на 1h
        ex = None
        for j in range(k0, k0+HB):
            if H1[j] >= sl: ex = (j, -1.0); break
            if L1[j] <= tp: ex = (j, 6.0); break
        if ex is None: ex = (k0+HB-1, (e-C1[k0+HB-1])/rk)
        base = ex[1]
        # перша бичача 1h дивергенція: дно b після входу, підтверджена до виходу
        m = (bull_b >= k0) & (bull_conf < ex[0]) if len(bull) else np.array([], bool)
        ev = None
        if m.any(): ev = int(bull_conf[m][0])
        r_close = r_be = r_lossonly = r_profonly = base
        if ev is not None:
            px = C1[ev]; rnow = (e-px)/rk
            r_close = rnow
            # беззбиток: з наступної години стоп = вхід
            rb = None
            for j in range(ev+1, k0+HB):
                if H1[j] >= e: rb = 0.0; break
                if L1[j] <= tp: rb = 6.0; break
            r_be = rb if rb is not None else (e-C1[k0+HB-1])/rk
            r_lossonly = rnow if rnow < 0 else base
            r_profonly = rnow if rnow > 0 else base
        strong = hh >= 0.06 and cd >= 0.177
        rows.append(dict(s=s, yr=pd.to_datetime(t[i], unit="s").year, strong=strong, ev=ev is not None, ev_h=(ev-k0) if ev is not None else np.nan,
                         rnow=((e-C1[ev])/rk) if ev is not None else np.nan, base=10*(base-fee), close=10*(r_close-fee), be=10*(r_be-fee), loss=10*(r_lossonly-fee), prof=10*(r_profonly-fee)))
        busy = i + 48
R = pd.DataFrame(rows); R["per"] = np.where(R.yr <= 2024, "22–24", "25–26")
E = R[R.ev]; N = R[~R.ev]
print(f"угод {len(R)}; з бичачою 1h дивергенцією після входу {len(E)} ({100*len(E)/len(R):.0f}%), медіана через {E.ev_h.median():.0f} год; у момент дивергенції угода в плюсі {100*(E.rnow>0).mean():.0f}%")
f = lambda x: f"${x.mean():+.2f} ({100*(x>0).mean():.0f}% у плюсі) · 22–24 {x[R.loc[x.index,'per']=='22–24'].mean():+.2f} | 25–26 {x[R.loc[x.index,'per']=='25–26'].mean():+.2f}"
print("\nУгоди З дивергенцією, тримати як зараз:", f(E.base)); print("Угоди БЕЗ дивергенції:                   ", f(N.base))
print("\nВаріанти на всіх угодах (на угоду / разом):")
for k, nm in (("base","тримати як зараз"),("close","закрити одразу"),("be","стоп у беззбиток"),("loss","закрити лише якщо в мінусі"),("prof","закрити лише якщо в плюсі")):
    x = R[k]; print(f"  {nm:<28} {f(x)} · разом ${x.sum():+,.0f} · найсильніші ${x[R.strong].mean():+.2f}")
print("\nПо роках (тримати / закрити / беззбиток):"); print(R.groupby("yr")[["base","close","be"]].sum().round(0).to_string())
