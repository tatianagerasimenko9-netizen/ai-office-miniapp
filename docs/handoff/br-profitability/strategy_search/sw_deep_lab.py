"""Прохання власниці 17.12.2026: не зменшувати кількість угод, а зменшити втрати/просадку і збільшити прибуток СВІНГу. Ознаки на вході (CVD-дивергенції, RSI 1h/4h/1d,
сильні рівні старшого ТФ, вчорашні рівні) і способи поводження з «поганими» угодами: не брати / половинний ризик / перевернути (SW-правила: стоп 3×ATR4h, ціль 6R, ≤60 барів 4h).
Вибір на 2022–24, перевірка 2025–26. ГІПОТЕЗА."""
import numpy as np, pandas as pd, sys, pickle
SW = pd.read_csv(sys.argv[1]); H = pickle.load(open(sys.argv[2], "rb"))
def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); u = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1 / n, adjust=False).mean(); w = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + u / w.replace(0, np.nan))).to_numpy()
def divs(t, h, l, cv, K=3):
    n = len(h); bull, bear = [], []; st = t[1] - t[0]
    lp = [i for i in range(K, n - K) if l[i] == l[i - K:i + K + 1].min()]; hp = [i for i in range(K, n - K) if h[i] == h[i - K:i + K + 1].max()]
    for a, b in zip(lp[:-1], lp[1:]):
        if 5 <= b - a <= 60 and l[b] < l[a] and cv[b] > cv[a]: bull.append(t[b + K] + st)
    for a, b in zip(hp[:-1], hp[1:]):
        if 5 <= b - a <= 60 and h[b] > h[a] and cv[b] < cv[a]: bear.append(t[b + K] + st)
    return np.array(bull), np.array(bear)
F = {}
for (s, tf), a in H.items():
    if tf != "1h": continue
    df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    t, o, h, l, c, v, tb = (df[x].to_numpy() for x in ("t", "o", "h", "l", "c", "v", "tb")); cv = np.cumsum(2 * tb - v)
    b1, s1 = divs(t, h, l, cv)
    g = df.groupby(df.t // 14400 * 14400).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum")).reset_index(drop=True)
    b4, s4 = divs(g.t.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), np.cumsum(2 * g.tb.to_numpy() - g.v.to_numpy()))
    D = df.groupby(df.t // 86400).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    dpiv_lo = [D.index[i] for i in range(5, len(D) - 5) if D.l.iloc[i] == D.l.iloc[i - 5:i + 6].min()]   # денні опори (k=5), підтверджені через 5 днів
    dpiv_hi = [D.index[i] for i in range(5, len(D) - 5) if D.h.iloc[i] == D.h.iloc[i - 5:i + 6].max()]
    F[s + "USDT"] = dict(t=t, c=c, r1=rsi(c), g=g, r4=rsi(g.c.to_numpy()), D=D, rD=pd.Series(rsi(D.c.to_numpy()), index=D.index), b1=b1, s1=s1, b4=b4, s4=s4,
                         plo=np.array(dpiv_lo), phi=np.array(dpiv_hi))
def sim(g, i0, side, e, A):
    """SW-угода від 4h-бару i0 (вхід за відкриттям i0): стоп 3×ATR, ціль 6R, ≤60 барів; R мінус комісія 0,15%."""
    h, l, c = g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy(); rk = 3 * A; n = len(c)
    for j in range(i0, min(n, i0 + 60)):
        if (l[j] <= e - rk) if side > 0 else (h[j] >= e + rk): return -1 - 0.0015 * e / rk, j
        if (h[j] >= e + 6 * rk) if side > 0 else (l[j] <= e - 6 * rk): return 6 - 0.0015 * e / rk, j
    j = min(n - 1, i0 + 59); return side * (c[j] - e) / rk - 0.0015 * e / rk, j
rows = []
for r in SW.itertuples():
    f = F.get(r.sym)
    if f is None: continue
    te = r.ts + 14400; g = f["g"]; i0 = int(np.searchsorted(g.t.to_numpy(), te))
    if i0 >= len(g) or g.t.iloc[i0] != te: continue
    e = float(g.o.iloc[i0]); A = r.atr_pct * e; i1 = np.searchsorted(f["t"], te) - 1; dday = int(te // 86400)
    if A <= 0 or i1 < 0 or (dday - 1) not in f["D"].index: continue
    sd = int(r.side); D = f["D"]
    opp1 = f["b1"] if sd < 0 else f["s1"]; opp4 = f["b4"] if sd < 0 else f["s4"]
    Dp = D[D.index < dday]; yH, yL = Dp.h.iloc[-1], Dp.l.iloc[-1]; lo20, hi20 = Dp.l.iloc[-20:].min(), Dp.h.iloc[-20:].max(); lo60, hi60 = Dp.l.iloc[-60:].min(), Dp.h.iloc[-60:].max()
    piv = f["plo"] if sd < 0 else f["phi"]; piv = piv[(piv <= dday - 6) & (piv >= dday - 120)]
    lv = (D.l.loc[piv] if sd < 0 else D.h.loc[piv]).to_numpy() if len(piv) else np.array([])
    ahead = lv[(sd * (e - lv) > 0)] if len(lv) else lv                  # рівні старшого ТФ на шляху угоди (під входом для SHORT)
    dl = (np.min(np.abs(e - ahead)) / A) if len(ahead) else 99.0
    R0, _ = sim(g, i0, sd, e, A); Rf, _ = sim(g, i0, -sd, e, A)
    rows.append(dict(sym=r.sym, side=sd, yr=r.y, te=te, R=R0, Rflip=Rf,
                     o1=bool(np.any((opp1 <= te) & (opp1 > te - 86400))), o4=bool(np.any((opp4 <= te) & (opp4 > te - 2 * 86400))),
                     r1=f["r1"][i1], r4=f["r4"][i0 - 1] if i0 > 0 else np.nan, rD=f["rD"].get(dday - 1, np.nan),
                     dY=sd * (e - (yL if sd < 0 else yH)) / A, d20=sd * (e - (lo20 if sd < 0 else hi20)) / A, d60=sd * (e - (lo60 if sd < 0 else hi60)) / A, dLvl=dl))
X = pd.DataFrame(rows); X["per"] = np.where(X.yr <= 2024, "A", "B"); X["u"] = 10 * X.R
X.to_csv(sys.argv[3], index=False); print("угод", len(X), f"на угоду ${X.u.mean():+.2f}; (у файлі SW +${SW.usd.mean():.2f})")
for sd, nm in ((-1, "SHORT"), (1, "LONG")):
    Q = X[X.side == sd]; print(f"\n== СВІНГ {nm}: n={len(Q)} ${Q.u.mean():+.2f} (A {Q[Q.per=='A'].u.mean():+.2f} | B {Q[Q.per=='B'].u.mean():+.2f}) ==")
    for f_ in ("r1", "r4", "rD", "dY", "d20", "d60", "dLvl"):
        A_ = Q[Q.per == "A"]; q = A_[f_].quantile([1/3, 2/3]).to_numpy()
        cut = lambda Z: pd.cut(Z[f_], [-np.inf, q[0], q[1], np.inf], labels=False)
        s = "".join(f" | {k+1}: A {Q[(Q.per=='A')&(cut(Q)==k)].u.mean():+.2f} B {Q[(Q.per=='B')&(cut(Q)==k)].u.mean():+.2f}" for k in range(3))
        print(f"  {f_:5} межі {q[0]:.2f}/{q[1]:.2f}{s}")
