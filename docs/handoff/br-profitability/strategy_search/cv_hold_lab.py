"""Скільки тримати 💠 ДИВЕРГЕНЦІЮ (питання власниці 18.12.2026). Ті самі сигнали, що надсилаються (BTC за добу ≤ +0,44%, без слабких і «вигорілих»), 44 монети 4h 2022–26.
Стоп +2×ATR, ціль 6R; змінюємо лише максимальний строк H (днів). Комісія 0,25% круг. ГІПОТЕЗА."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); FEE = 0.0025
def bars(a):
    df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t")
    return df.groupby(df.t // 14400 * 14400).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum")).reset_index(drop=True)
bt = bars(H[("BTC", "1h")]); bd = bt.groupby(bt.t // 86400).c.last()
HOLDS = (6, 12, 18, 24, 36, 48, 60, 72)                    # барів по 4 год = 1, 2, 3, 4, 6, 8, 10, 12 днів
rows = []
for (s, tf), a in H.items():
    if tf != "1h": continue
    df = bars(a); t, o, h, l, c, v, tb = (df[k].to_numpy() for k in ("t", "o", "h", "l", "c", "v", "tb")); n = len(c)
    cv = np.cumsum(2 * tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
    vm = pd.Series(v).rolling(60).mean().to_numpy(); hp = [i for i in range(3, n - 3) if h[i] == h[i - 3:i + 4].max()]; busy = -1
    for a_, b_ in zip(hp[:-1], hp[1:]):
        i = b_ + 3
        if not 5 <= b_ - a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i + 1 >= n - 73 or i <= busy or not A[i] > 0 or np.isnan(m2[i]) or not c[i] < m2[i]: continue
        dd = int(t[i] // 86400)
        try: b1 = bd.loc[dd] / bd.loc[dd - 1] - 1
        except KeyError: continue
        hh = h[b_] / h[a_] - 1; cd = (cv[a_] - cv[b_]) / (vm[i] + 1e-9)
        if b1 > 0.00436 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
        e = o[i + 1]; rk = 2 * A[i]; out = {}; stop_at = None; tp_at = None; mfe = 0; mfe_bar = 0
        for j in range(i + 1, i + 1 + 72):
            if h[j] >= e + rk: stop_at = j - i; break
            if l[j] <= e - 6 * rk: tp_at = j - i; break
            if (e - l[j]) / rk > mfe: mfe = (e - l[j]) / rk; mfe_bar = j - i
        for Hh in HOLDS:
            if stop_at is not None and stop_at <= Hh: r = -1.0
            elif tp_at is not None and tp_at <= Hh: r = 6.0
            else: r = (e - c[i + Hh]) / rk
            out[Hh] = 10 * (r - FEE * e / rk)
        strong = hh >= 0.06 and cd >= 0.177
        rows.append(dict(s=s, yr=pd.to_datetime(t[i], unit="s").year, strong=strong, stop_at=stop_at, tp_at=tp_at, mfe=mfe, mfe_d=mfe_bar / 6, **{f"h{k}": v_ for k, v_ in out.items()}))
        busy = i + (stop_at or tp_at or 48)
R = pd.DataFrame(rows); R["per"] = np.where(R.yr <= 2024, "22–24", "25–26")
print("угод", len(R))
print("\nСтрок тримання → на угоду ($10 ризику), у плюсі, 2022–24 | 2025–26, разом")
for k in HOLDS:
    x = R[f"h{k}"]; print(f"  {k//6:>2} дн: ${x.mean():+.2f} · у плюсі {100*(x>0).mean():.0f}% · {x[R.per=='22–24'].mean():+.2f} | {x[R.per=='25–26'].mean():+.2f} · разом ${x.sum():+,.0f} · найсильніші ${x[R.strong].mean():+.2f}")
print(f"\nСтоп спрацював: {100*R.stop_at.notna().mean():.0f}% (медіана через {R.stop_at.median()/6:.1f} дн); тейк: {100*R.tp_at.notna().mean():.0f}% (медіана через {R.tp_at.median()/6:.1f} дн)")
print(f"Найкращий момент угоди (макс. плюс): медіана на {R.mfe_d.median():.1f} дн; 75% — до {R.mfe_d.quantile(.75):.1f} дн")
for d in (1, 2, 3, 4, 6, 8):
    q = R[R.stop_at.isna() | (R.stop_at > d * 6)]; print(f"  ще в угоді після {d} дн: {100*len(q)/len(R):.0f}%")
