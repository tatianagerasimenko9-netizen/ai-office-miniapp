"""Контекст перед патерном CVD (питання власниці 19.12.2026: «після сильного проливу чи росту — чи дає це визначеність, чи береже від раннього входу»). ГІПОТЕЗА.
44 монети 4h 2022–26, вершини/дна k=3, проміжок 5–60 барів. Рух ДО патерну: від макс./мін. за 30 барів (5 діб) до першої точки патерну.
A) LONG після падіння: (1) конвергенція — нижча вершина, вищий CVD; (2) бичача дивергенція — нижче дно, вищий CVD; (3) контроль — нижче дно без умови CVD («ловити ніж»).
B) SHORT після росту: ведмежа дивергенція — вища вершина, нижчий CVD; контроль — вища вершина без умови CVD. Стоп 2×ATR, ціль 3R і 6R, до 48 барів, комісія 0,10%."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); rows = []
for (s, tf), a in H.items():
    if tf != "1h": continue
    d = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t")
    g = d.groupby(d.t // 14400 * 14400).agg(t=("t","first"), h=("h","max"), l=("l","min"), c=("c","last"), v=("v","sum"), tb=("tb","sum")).reset_index(drop=True)
    t, h, l, c, v, tb = (g[k].to_numpy() for k in ("t","h","l","c","v","tb")); n = len(c)
    cv = np.cumsum(2*tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))).rolling(14).mean().to_numpy()
    hp = [i for i in range(3, n-3) if h[i] == h[i-3:i+4].max()]; lp = [i for i in range(3, n-3) if l[i] == l[i-3:i+4].min()]
    def trade(i, sd):
        e = c[i]; rk = 2*A[i]; fee = 0.001*e/rk; out = {}
        for T in (3, 6):
            r = None
            for j in range(i+1, i+49):
                if (l[j] <= e-rk) if sd > 0 else (h[j] >= e+rk): r = -1.0; break
                if (h[j] >= e+T*rk) if sd > 0 else (l[j] <= e-T*rk): r = float(T); break
            if r is None: r = sd*(c[i+48]-e)/rk
            out[T] = 10*(r-fee)
        return out
    for P, kindset in ((hp, "H"), (lp, "L")):
        for a_, b_ in zip(P[:-1], P[1:]):
            i = b_ + 3
            if not 5 <= b_-a_ <= 60 or i+50 >= n or a_ < 31 or not A[i] > 0: continue
            drop = c[a_] / h[a_-30:a_+1].max() - 1; rise = c[a_] / l[a_-30:a_+1].min() - 1
            maj = s.startswith(("BTC","ETH")); yr = pd.to_datetime(t[i], unit="s").year
            if kindset == "H" and h[b_] < h[a_]:        # нижча вершина
                rows.append(dict(kind="conv" if cv[b_] > cv[a_] else "lowerhigh", sd=1, move=drop, maj=maj, yr=yr, **{f"r{k}": x for k, x in trade(i, 1).items()}))
            if kindset == "L" and l[b_] < l[a_]:        # нижче дно
                rows.append(dict(kind="bull" if cv[b_] > cv[a_] else "lowerlow", sd=1, move=drop, maj=maj, yr=yr, **{f"r{k}": x for k, x in trade(i, 1).items()}))
            if kindset == "H" and h[b_] > h[a_]:        # вища вершина
                rows.append(dict(kind="bear" if cv[b_] < cv[a_] else "higherhigh", sd=-1, move=rise, maj=maj, yr=yr, **{f"r{k}": x for k, x in trade(i, -1).items()}))
R = pd.DataFrame(rows); p = R.yr <= 2024
def line(nm, q):
    if len(q) < 25: print(f"    {nm}: замало ({len(q)})"); return
    pp = q.yr <= 2024
    print(f"    {nm}: n={len(q)} · ціль 3R ${q.r3.mean():+.2f} · 6R ${q.r6.mean():+.2f} (6R: {q.r6[pp].mean():+.2f} | {q.r6[~pp].mean():+.2f}) · у плюсі {100*(q.r6>0).mean():.0f}%")
print("A) LONG — що було ДО патерну (падіння від макс. 5 діб):")
for lo, hi, nm in ((-0.03, 1, "без падіння (> −3%)"), (-0.08, -0.03, "падіння 3–8%"), (-0.15, -0.08, "сильне падіння 8–15%"), (-1, -0.15, "дуже сильне падіння > 15%")):
    print(f"  {nm}:")
    for k, lab in (("conv", "конвергенція (нижча вершина, CVD вищий)"), ("bull", "бичача дивергенція (нижче дно, CVD вищий)"), ("lowerlow", "контроль: нижче дно без CVD")):
        line(lab, R[(R.kind == k) & (R.move > lo) & (R.move <= hi)])
print("\nB) SHORT — що було ДО патерну (ріст від мін. 5 діб):")
for lo, hi, nm in ((-1, 0.03, "без росту (< +3%)"), (0.03, 0.08, "ріст 3–8%"), (0.08, 0.15, "сильний ріст 8–15%"), (0.15, 9, "дуже сильний ріст > 15%")):
    print(f"  {nm}:")
    for k, lab in (("bear", "ведмежа дивергенція (вища вершина, CVD нижчий)"), ("higherhigh", "контроль: вища вершина без CVD")):
        line(lab, R[(R.kind == k) & (R.move >= lo) & (R.move < hi)])
print("\nBTC/ETH окремо, сильний рух ≥ 8%:")
line("конвергенція після падіння", R[R.maj & (R.kind == "conv") & (R.move <= -0.08)])
line("бичача дивергенція після падіння", R[R.maj & (R.kind == "bull") & (R.move <= -0.08)])
line("контроль: нижче дно після падіння", R[R.maj & (R.kind == "lowerlow") & (R.move <= -0.08)])
line("ведмежа дивергенція після росту", R[R.maj & (R.kind == "bear") & (R.move >= 0.08)])
line("контроль: вища вершина після росту", R[R.maj & (R.kind == "higherhigh") & (R.move >= 0.08)])
