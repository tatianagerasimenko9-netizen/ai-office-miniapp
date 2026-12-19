"""💠 ДИВЕРГЕНЦІЯ за годиною сигналу (Київ, UTC+2) і варіант «вхід після 18:00» (питання власниці 18.12.2026). ГІПОТЕЗА.
Сигнали як надсилаються (BTC ≤ +0,44%, без слабких/«вигорілих»), стоп +2×ATR, ціль 6R (ціни з картки), 8 діб, комісія 0,25%.
W: для сигналів 06:00–14:00 вхід на відкритті 19:00 Києва за ринком; стоп і тейк — ті самі ціни; якщо ціна вже за стопом/тейком — пропуск ($0)."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); FEE = 0.0025; KY = 7200
def bars4(df): return df.groupby(df.t // 14400 * 14400).agg(t=("t","first"), o=("o","first"), h=("h","max"), l=("l","min"), c=("c","last"), v=("v","sum"), tb=("tb","sum")).reset_index(drop=True)
b = pd.DataFrame(H[("BTC","1h")], columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t"); bd = b.groupby(b.t // 86400).c.last()
rows = []
for (s, tf), a in H.items():
    if tf != "1h": continue
    d1 = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    T1, H1, L1, C1, O1 = (d1[k].to_numpy() for k in ("t","h","l","c","o")); n1 = len(T1); ix = {int(x): k for k, x in enumerate(T1)}
    df = bars4(d1); t, o, h, l, c, v, tb = (df[k].to_numpy() for k in ("t","o","h","l","c","v","tb")); n = len(c)
    cv = np.cumsum(2*tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
    vm = pd.Series(v).rolling(60).mean().to_numpy(); hp = [i for i in range(3, n-3) if h[i] == h[i-3:i+4].max()]; busy = -1
    for a_, b_ in zip(hp[:-1], hp[1:]):
        i = b_ + 3
        if not 5 <= b_-a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i+1 >= n-50 or i <= busy or not A[i] > 0 or np.isnan(m2[i]) or not c[i] < m2[i]: continue
        dd = int(t[i] // 86400)
        try: b1 = bd.loc[dd] / bd.loc[dd-1] - 1
        except KeyError: continue
        hh = h[b_]/h[a_]-1; cd = (cv[a_]-cv[b_])/(vm[i]+1e-9)
        if b1 > 0.00436 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
        k0 = ix.get(int(t[i+1]))
        if k0 is None or k0 + 200 >= n1: continue
        e = O1[k0]; rk = 2*A[i]; sl = e+rk; tp = e-6*rk; HB = 192
        def sim(k, en):
            for j in range(k, k0+HB):
                if H1[j] >= sl: return -1.0 * rk / (sl-en) if False else (en - sl) / (sl - en)
                if L1[j] <= tp: return (en - tp) / (sl - en)
            return (en - C1[k0+HB-1]) / (sl - en)
        base = 10 * (sim(k0, e) - FEE*e/rk)
        hr = ((int(t[i+1]) + KY) // 3600) % 24
        w = base
        if hr in (6, 10, 14):
            k1 = k0
            while k1 < k0 + 24 and ((int(T1[k1]) + KY) // 3600) % 24 != 19: k1 += 1
            hit = (H1[k0:k1].max() >= sl) or (L1[k0:k1].min() <= tp)
            en = O1[k1]
            w = 0.0 if hit or en >= sl or en <= tp else 10 * (sim(k1, en) - FEE*en/(sl-en))
        rows.append(dict(yr=pd.to_datetime(t[i], unit="s").year, hr=hr, day=int(t[i+1]//86400), base=base, w=w))
        busy = i + 48
R = pd.DataFrame(rows); p = R.yr <= 2024
print(f"сигналів {len(R)}\nГодина сигналу (Київ): угод · $ на угоду · у плюсі · 22–24 | 25–26")
for hr, g in R.groupby("hr"):
    q = g.base; print(f"  {hr:02d}:00  {len(g):4d} · ${q.mean():+.2f} · {100*(q>0).mean():.0f}% · {q[g.yr<=2024].mean():+.2f} | {q[g.yr>2024].mean():+.2f}")
def dd(x): u = x.groupby(R.day).sum().sort_index().cumsum().to_numpy(); return (u - np.maximum.accumulate(np.r_[0, u])[1:]).min()
m = R.hr.isin([6, 10, 14])
for nm, x in (("як зараз (вхід одразу)", R.base), ("06–14 → вхід о 19:00", R.w), ("06–14 не брати зовсім", R.base.where(~m, 0.0))):
    print(f"{nm}: ${x.sum():+,.0f} · ${x.mean():+.2f}/сигнал · 22–24 {x[p].mean():+.2f} | 25–26 {x[~p].mean():+.2f} · падіння ${dd(x):,.0f}")
print(f"лише сигнали 06–14: вхід одразу ${R.base[m].mean():+.2f} · о 19:00 ${R.w[m].mean():+.2f} (пропущено {100*(R.w[m]==0).mean():.0f}%)")
