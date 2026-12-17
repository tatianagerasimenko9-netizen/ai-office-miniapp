"""Ідея власниці 17.12.2026 (BTC 16.12, ранковий огляд Лева): ціна «розхитується» за рівні — вчорашній мінімум/максимум; винос за рівень + дивергенція CVD + повернення → угода в інший бік,
широкий стоп за винос, ціль — протилежний рівень. Числа — ГІПОТЕЗА. Записано ДО запуску.
LONG: протягом дня ціна (1h або 15m) пробила вчорашній мінімум (YL) — винос; свінг-мінімум b нижче YL (k=3); попередній свінг-мінімум a (5–60 барів раніше) вище за b;
  ДИВЕРГЕНЦІЯ = CVD у b вищий, ніж у a. Вхід: перше закриття бару назад ВИЩЕ YL після підтвердження b (не пізніше 24 барів). Стоп: мінімум b − s×ATR (s = 0,25 / 1 / 2).
  Ціль: T1 вчорашній максимум (YH); T2 середина вчорашнього дня; T3 2R. Утримання 48 год. SHORT — дзеркально (вчорашній максимум).
Контроль: ті самі виноси й повернення, але БЕЗ дивергенції CVD. Комісія 0,10% круг + 0,05% прослизання. Ризик $10. 2022–24 | 2025–26."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); FEE = 0.0015; K = 3; rows = []
def run(s, tf, a):
    df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t").reset_index(drop=True)
    t, o, h, l, c, v, tb = (df[x].to_numpy() for x in ("t", "o", "h", "l", "c", "v", "tb")); n = len(c); sec = int(t[1] - t[0])
    cv = np.cumsum(2 * tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    day = (t // 86400).astype(int); dd = pd.DataFrame({"d": day, "h": h, "l": l}).groupby("d").agg(h=("h", "max"), l=("l", "min"))
    YH = pd.Series(day).map(dd.h.shift(1)).to_numpy(); YL = pd.Series(day).map(dd.l.shift(1)).to_numpy()
    hold = int(48 * 3600 / sec)
    for side in (1, -1):
        P = l if side > 0 else h
        piv = [i for i in range(K, n - K) if (P[i] == P[i - K:i + K + 1].min() if side > 0 else P[i] == P[i - K:i + K + 1].max())]
        last_used = -1
        for a_, b_ in zip(piv[:-1], piv[1:]):
            lvl = YL[b_] if side > 0 else YH[b_]; opp = YH[b_] if side > 0 else YL[b_]
            if not (lvl == lvl and opp == opp) or not 5 <= b_ - a_ <= 60: continue
            if not ((P[b_] < lvl) if side > 0 else (P[b_] > lvl)): continue                 # винос за рівень
            if not ((P[b_] < P[a_]) if side > 0 else (P[b_] > P[a_])): continue              # новий екстремум ціни
            div = (cv[b_] > cv[a_]) if side > 0 else (cv[b_] < cv[a_])
            j0 = b_ + K; ent = None
            for j in range(j0, min(n - hold - 1, j0 + 24)):
                if (c[j] > lvl) if side > 0 else (c[j] < lvl): ent = j; break               # повернення за рівень
                if (l[j] < P[b_]) if side > 0 else (h[j] > P[b_]): break                     # новий екстремум — сценарій зламано
            if ent is None or ent <= last_used or not A[ent] > 0: continue
            e = c[ent]; out = {}
            for sx in (0.25, 1.0, 2.0):
                sl = P[b_] - side * sx * A[ent]; rk = side * (e - sl)
                if rk <= 0: continue
                for nm, tp in (("T1", opp), ("T2", (lvl + opp) / 2), ("T3", e + side * 2 * rk)):
                    if side * (tp - e) <= 0.3 * rk: out[(sx, nm)] = np.nan; continue
                    r = None
                    for k in range(ent + 1, ent + 1 + hold):
                        if (l[k] <= sl) if side > 0 else (h[k] >= sl): r = -1.0; break
                        if (h[k] >= tp) if side > 0 else (l[k] <= tp): r = side * (tp - e) / rk; break
                    if r is None: r = side * (c[ent + hold] - e) / rk
                    out[(sx, nm)] = 10 * (r - FEE * e / rk)
            last_used = ent + hold // 4
            rows.append(dict(s=s, tf=tf, side=side, div=div, yr=pd.to_datetime(t[ent], unit="s").year, stop_pct=(P[b_] and abs(e - P[b_]) / e), **{f"{k[0]}_{k[1]}": v_ for k, v_ in out.items()}))
for (s, tf), a in H.items(): run(s, tf, a)
R = pd.DataFrame(rows); R["per"] = np.where(R.yr <= 2024, "22–24", "25–26"); R.to_csv(sys.argv[2], index=False)
print("випадків", len(R), "з дивергенцією", int(R["div"].sum()))
for tf in ("15m", "1h"):
    for side, nm in ((1, "LONG після виносу вниз"), (-1, "SHORT після виносу вгору")):
        q = R[(R.tf == tf) & (R.side == side)]
        for col in [c_ for c_ in R.columns if "_T" in c_]:
            d1, d0 = q[q["div"]][col].dropna(), q[~q["div"]][col].dropna()
            f = lambda x, p: x[q.loc[x.index, "per"] == p].mean()
            print(f"{tf:>3} {nm:24} стоп {col.split('_')[0]:>4}×ATR ціль {col.split('_')[1]} | З ДИВЕРГ n={len(d1):4} ${d1.mean():+.2f} у плюсі {100*(d1>0).mean():.0f}% (22–24 {f(d1,'22–24'):+.2f} | 25–26 {f(d1,'25–26'):+.2f}) | БЕЗ n={len(d0):4} ${d0.mean():+.2f} (22–24 {f(d0,'22–24'):+.2f} | 25–26 {f(d0,'25–26'):+.2f})")
