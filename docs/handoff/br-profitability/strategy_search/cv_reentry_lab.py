"""Повторний вхід у 💠 ДИВЕРГЕНЦІЮ після стопа (як FN/FV для СВІНГу). Сигнали як надсилаються, стоп +2×ATR, ціль 6R, 8 діб, комісія 0,25%.
Після стопа: протягом 72 год 1h-закриття назад нижче ціни ПЕРШОГО входу → SHORT на цьому закритті; стоп = макс. після стопа + 0,1 ATR; ціль — та сама ціна; до 8 діб від повторного входу. ГІПОТЕЗА."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); FEE = 0.0025
b = pd.DataFrame(H[("BTC","1h")], columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t"); bd = b.groupby(b.t // 86400).c.last()
rows = []
for (s, tf), a in H.items():
    if tf != "1h": continue
    d1 = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    T1, O1, H1, L1, C1 = (d1[k].to_numpy() for k in ("t","o","h","l","c")); ix = {int(x): k for k, x in enumerate(T1)}; N1 = len(T1)
    g = d1.groupby(d1.t // 14400 * 14400).agg(t=("t","first"), h=("h","max"), l=("l","min"), c=("c","last"), v=("v","sum"), tb=("tb","sum")).reset_index(drop=True)
    t, h, l, c, v, tb = (g[k].to_numpy() for k in ("t","h","l","c","v","tb")); n = len(c)
    cv = np.cumsum(2*tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
    vm = pd.Series(v).rolling(60).mean().to_numpy(); hp = [i for i in range(3, n-3) if h[i] == h[i-3:i+4].max()]; busy = -1
    for a_, b_ in zip(hp[:-1], hp[1:]):
        i = b_ + 3
        if not 5 <= b_-a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i+1 >= n-60 or i <= busy or not A[i] > 0 or np.isnan(m2[i]) or not c[i] < m2[i]: continue
        dd = int(t[i] // 86400)
        try: b1 = bd.loc[dd] / bd.loc[dd-1] - 1
        except KeyError: continue
        hh = h[b_]/h[a_]-1; cd = (cv[a_]-cv[b_])/(vm[i]+1e-9)
        if b1 > 0.00436 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
        k0 = ix.get(int(t[i+1]))
        if k0 is None or k0 + 192 + 72 + 192 >= N1: continue
        e = O1[k0]; rk = 2*A[i]; sl = e+rk; tp = e-6*rk; ks = None; r1 = None
        for j in range(k0, k0+192):
            if H1[j] >= sl: ks = j; r1 = -1.0; break
            if L1[j] <= tp: r1 = 6.0; break
        if r1 is None: r1 = (e - C1[k0+191])/rk
        busy = i + 48
        row = dict(yr=pd.to_datetime(t[i], unit="s").year, first=10*(r1 - FEE*e/rk), re=None)
        if ks is not None:
            mx = H1[ks]; ent = None
            for j in range(ks+1, ks+73):
                mx = max(mx, H1[j])
                if C1[j] < e: ent = j; break
            if ent is not None:
                e2 = C1[ent]; sl2 = mx + 0.1*A[i]; r2 = None
                if sl2 > e2 and tp < e2:
                    for j in range(ent+1, ent+193):
                        if H1[j] >= sl2: r2 = -1.0; break
                        if L1[j] <= tp: r2 = (e2-tp)/(sl2-e2); break
                    if r2 is None: r2 = (e2 - C1[ent+192])/(sl2-e2)
                    row["re"] = 10*(r2 - FEE*e2/(sl2-e2)); row["re_R"] = (e2-tp)/(sl2-e2)
        rows.append(row)
R = pd.DataFrame(rows); X = R[R.re.notna()]; p = X.yr <= 2024
print(f"сигналів {len(R)} · стопів {int((R['first'] < -9).sum())} · повторних входів {len(X)} ({100*len(X)/max(1,(R['first'] < -9).sum()):.0f}% стопів)")
print(f"повторний вхід: ${X.re.mean():+.2f}/вхід · у плюсі {100*(X.re>0).mean():.0f}% · 2022–24 {X.re[p].mean():+.2f} | 2025–26 {X.re[~p].mean():+.2f} · разом ${X.re.sum():+,.0f} · тейк у ризиках медіана {X.re_R.median():.1f}")
print("по роках:", ", ".join(f"{y}: ${g.re.mean():+.2f} ({len(g)})" for y, g in X.groupby("yr")))
print(f"для порівняння: перші входи ${R['first'].mean():+.2f}/сигнал, разом ${R['first'].sum():+,.0f}")
