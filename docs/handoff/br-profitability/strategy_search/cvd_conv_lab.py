"""«Конвергенція CVD» на вершинах (пост Sync&Trade 19.12, BTC 4h): друга вершина ціни НИЖЧА, а CVD на ній ВИЩИЙ → LONG? 44 монети, 4h, 2022–26, k=3, проміжок 5–60 барів.
Вхід на закритті бару підтвердження (b+3), стоп 2×ATR, цілі 2/3/6R, до 48 барів, комісія 0,10%. Контроль — ті самі пари нижчих вершин без умови CVD. Окремо: тренд (MA200) і лише BTC/ETH. ГІПОТЕЗА."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); rows = []
for (s, tf), a in H.items():
    if tf != "1h": continue
    d = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t")
    g = d.groupby(d.t // 14400 * 14400).agg(t=("t","first"), o=("o","first"), h=("h","max"), l=("l","min"), c=("c","last"), v=("v","sum"), tb=("tb","sum")).reset_index(drop=True)
    t, o, h, l, c, v, tb = (g[k].to_numpy() for k in ("t","o","h","l","c","v","tb")); n = len(c)
    cv = np.cumsum(2*tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
    hp = [i for i in range(3, n-3) if h[i] == h[i-3:i+4].max()]
    for a_, b_ in zip(hp[:-1], hp[1:]):
        i = b_ + 3
        if not 5 <= b_-a_ <= 60 or not h[b_] < h[a_] or i+50 >= n or not A[i] > 0 or np.isnan(m2[i]): continue
        conv = cv[b_] > cv[a_]; e = c[i]; rk = 2*A[i]; fee = 0.001*e/rk; res = {}
        for T in (2, 3, 6):
            r = None
            for j in range(i+1, i+49):
                if l[j] <= e-rk: r = -1.0; break
                if h[j] >= e+T*rk: r = float(T); break
            if r is None: r = (c[i+48]-e)/rk
            res[T] = 10*(r-fee)
        rows.append(dict(s=s, yr=pd.to_datetime(t[i], unit="s").year, conv=conv, up=c[i] > m2[i], major=s.startswith(("BTC","ETH")), d3=c[i+18]/e-1, d7=c[i+42]/e-1, **{f"r{T}": res[T] for T in res}))
R = pd.DataFrame(rows); R["per"] = np.where(R.yr <= 2024, "22–24", "25–26")
def show(nm, m):
    for cv_, lab in ((True, "КОНВЕРГЕНЦІЯ"), (False, "без неї (контроль)")):
        q = R[m & (R.conv == cv_)]
        if len(q) < 20: continue
        p = q.per == "22–24"
        print(f"  {nm} · {lab}: n={len(q)} · ціна через 3 дн {100*q.d3.median():+.1f}% / 7 дн {100*q.d7.median():+.1f}% · LONG 2R ${q.r2.mean():+.2f} 3R ${q.r3.mean():+.2f} 6R ${q.r6.mean():+.2f} ({q.r3[p].mean():+.2f} | {q.r3[~p].mean():+.2f} для 3R)")
print("LONG після нижчої вершини ціни; $ на угоду при $10:")
show("усі монети", R.s.notna())
show("тренд униз (нижче MA200), як BTC зараз", ~R.up)
show("тренд угору", R.up)
show("лише BTC/ETH", R.major)
show("BTC/ETH, тренд униз", R.major & ~R.up)
