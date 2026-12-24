"""💠 ДИВЕРГЕНЦІЯ: вхід одразу чи пізніше (питання власниці 20.12.2026: «можливо, вхід робити на 3 добу?»). ГІПОТЕЗА.
Сигнали як надсилаються; стоп і тейк — ті самі ЦІНИ, що на картці (+2 ATR, −6R); тримати до 8 діб від сигналу; ризик $10 на нову відстань стопу.
Пізній вхід за ринком через D годин; якщо до того вже стоп або тейк — пропуск ($0). Варіант «лише якщо ціна вище входу» — вхід через D год, тільки коли ціна вища за ціну картки (кращий вхід)."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); FEE = 0.0025
b = pd.DataFrame(H[("BTC","1h")], columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t"); bd = b.groupby(b.t // 86400).c.last()
DL = (0, 12, 24, 48, 72); rows = []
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
        if not 5 <= b_-a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i+1 >= n-50 or i <= busy or not A[i] > 0 or np.isnan(m2[i]) or not c[i] < m2[i]: continue
        dd = int(t[i] // 86400)
        try: b1 = bd.loc[dd] / bd.loc[dd-1] - 1
        except KeyError: continue
        hh = h[b_]/h[a_]-1; cd = (cv[a_]-cv[b_])/(vm[i]+1e-9)
        if b1 > 0.00436 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
        k0 = ix.get(int(t[i+1]))
        if k0 is None or k0 + 200 >= N1: continue
        busy = i + 48; e = O1[k0]; rk = 2*A[i]; sl = e+rk; tp = e-6*rk; row = dict(yr=pd.to_datetime(t[i], unit="s").year)
        for D in DL:
            kd = k0 + D
            pre = (H1[k0:kd].max() >= sl or L1[k0:kd].min() <= tp) if D else False
            e2 = O1[kd]
            if pre or not tp < e2 < sl: row[f"d{D}"] = 0.0; row[f"b{D}"] = 0.0; continue
            r = None
            for j in range(kd, k0+192):
                if H1[j] >= sl: r = -1.0; break
                if L1[j] <= tp: r = (e2-tp)/(sl-e2); break
            if r is None: r = (e2 - C1[k0+191])/(sl-e2)
            u = 10*(r - FEE*e2/(sl-e2)); row[f"d{D}"] = u; row[f"b{D}"] = u if (D == 0 or e2 > e) else 0.0
            row[f"f{D}"] = 1
        rows.append(row)
R = pd.DataFrame(rows).fillna(0); p = R.yr <= 2024
print(f"сигналів {len(R)}")
for D in DL:
    x = R[f"d{D}"]; y = R[f"b{D}"]; taken = (R.get(f"f{D}", 0) == 1).mean()
    print(f"  вхід через {D:>2} год: узято {100*taken:.0f}% · ${x.mean():+.2f}/сигнал ({x[p].mean():+.2f} | {x[~p].mean():+.2f}) · разом ${x.sum():+,.0f}" + (f"  ||  лише якщо ціна вища за вхід картки: ${y.mean():+.2f} ({y[p].mean():+.2f} | {y[~p].mean():+.2f}), узято {100*((y!=0)).mean():.0f}%" if D else ""))
