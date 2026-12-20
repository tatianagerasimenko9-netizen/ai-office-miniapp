"""Шлях ціни після дивергенції CVD (питання власниці 20.12.2026: «наскільки високо йде ціна після дивергенції, наскільки сильний шорт, і навпаки; рівні проколює і повертається?»). ГІПОТЕЗА.
44 монети 2022–26. SHORT — ведмежі дивергенції як надсилаються (тренд униз, BTC ≤ +0,44%, без слабких/«вигорілих»); LONG — бичачі (нижче дно + вищий CVD), усі.
Вхід на відкритті наступної години після підтвердження, шлях по 1h до 8 діб. ATR — 4h. «Пік» — друга вершина (дно) дивергенції."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb"))
b = pd.DataFrame(H[("BTC","1h")], columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t"); bd = b.groupby(b.t // 86400).c.last()
rows = []
for (s, tf), a in H.items():
    if tf != "1h": continue
    d1 = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    T1, O1, H1, L1, C1 = (d1[k].to_numpy() for k in ("t","o","h","l","c")); ix = {int(x): k for k, x in enumerate(T1)}
    g = d1.groupby(d1.t // 14400 * 14400).agg(t=("t","first"), h=("h","max"), l=("l","min"), c=("c","last"), v=("v","sum"), tb=("tb","sum")).reset_index(drop=True)
    t, h, l, c, v, tb = (g[k].to_numpy() for k in ("t","h","l","c","v","tb")); n = len(c)
    cv = np.cumsum(2*tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h-l, np.maximum(abs(h-pc), abs(l-pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
    vm = pd.Series(v).rolling(60).mean().to_numpy()
    for side in (-1, 1):
        P = [i for i in range(3, n-3) if (h[i] == h[i-3:i+4].max() if side < 0 else l[i] == l[i-3:i+4].min())]; busy = -1
        for a_, b_ in zip(P[:-1], P[1:]):
            i = b_ + 3
            if not 5 <= b_-a_ <= 60 or i+1 >= n-50 or i <= busy or not A[i] > 0 or np.isnan(m2[i]): continue
            if side < 0:
                if not (h[b_] > h[a_] and cv[b_] < cv[a_] and c[i] < m2[i]): continue
                dd = int(t[i] // 86400)
                try: b1 = bd.loc[dd] / bd.loc[dd-1] - 1
                except KeyError: continue
                hh = h[b_]/h[a_]-1; cd = (cv[a_]-cv[b_])/(vm[i]+1e-9)
                if b1 > 0.00436 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
                peak = h[b_]
            else:
                if not (l[b_] < l[a_] and cv[b_] > cv[a_]): continue
                peak = l[b_]
            k0 = ix.get(int(t[i+1]))
            if k0 is None or k0 + 192 >= len(T1): continue
            e = O1[k0]; Ai = A[i]; HB = 192
            seg_h, seg_l = H1[k0:k0+HB], L1[k0:k0+HB]
            adv = (seg_h - e) if side < 0 else (e - seg_l)           # хід проти нас
            fav = (e - seg_l) if side < 0 else (seg_h - e)           # хід у наш бік
            cum_adv = np.maximum.accumulate(adv); jmfe = int(np.argmax(fav))
            mae_before = cum_adv[jmfe]                               # найгірше проти нас ДО найкращої точки
            gap = (peak - e) * (-side)                               # відстань від входу до піку (у бік «проти нас»), >0 якщо пік далі
            pierce = (seg_h.max() - peak) if side < 0 else (peak - seg_l.min())   # наскільки проколола пік за 8 діб
            # проколола пік, а потім повернулась за вхід у наш бік?
            jp = np.argmax((seg_h > peak) if side < 0 else (seg_l < peak)) if pierce > 0 else None
            back = bool(jp is not None and np.any(((C1[k0+jp:k0+HB] < e) if side < 0 else (C1[k0+jp:k0+HB] > e))))
            rows.append(dict(side=side, s=s, yr=pd.to_datetime(t[i], unit="s").year, A=Ai, e=e, gapA=gap/Ai, mfeA=fav.max()/Ai, mfeP=fav.max()/e, maeA=mae_before/Ai, maeP=mae_before/e,
                             maxadvA=adv.max()/Ai, tmfe=jmfe, pierceA=pierce/Ai, pierced=pierce > 0, back=back))
            busy = i + 48
R = pd.DataFrame(rows)
q = lambda x, p: np.nanpercentile(x, p)
for side, nm in ((-1, "SHORT після ведмежої дивергенції (як надсилає офіс)"), (1, "LONG після бичачої дивергенції (усі)")):
    Q = R[R.side == side]; print(f"\n=== {nm}: {len(Q)} угод ===")
    print(f"Вхід від піку дивергенції: медіана {q(Q.gapA,50):.2f} ATR (25–75%: {q(Q.gapA,25):.2f}–{q(Q.gapA,75):.2f})")
    print(f"Наскільки ціна йде ПРОТИ нас до найкращої точки: медіана {q(Q.maeA,50):.2f} ATR ({100*q(Q.maeP,50):.1f}%), 75% — до {q(Q.maeA,75):.2f} ATR, 90% — до {q(Q.maeA,90):.2f} ATR")
    print(f"Наскільки йде В НАШ бік (найкраща точка за 8 діб): медіана {q(Q.mfeA,50):.2f} ATR ({100*q(Q.mfeP,50):.1f}%), 25% угод — понад {q(Q.mfeA,75):.2f} ATR, 10% — понад {q(Q.mfeA,90):.2f} ATR; коли: медіана {q(Q.tmfe,50)/24:.1f} доби")
    pr_ = Q[Q.pierced]
    print(f"Проколює пік дивергенції за 8 діб: {100*Q.pierced.mean():.0f}% угод; на скільки: медіана {q(pr_.pierceA,50):.2f} ATR, 75% — до {q(pr_.pierceA,75):.2f} ATR, 90% — до {q(pr_.pierceA,90):.2f} ATR")
    print(f"   з них потім повертаються за вхід у наш бік: {100*pr_.back.mean():.0f}%")
    for lo, hi in ((0, 1), (1, 2), (2, 4), (4, 99)):
        g = Q[(Q.mfeA >= lo) & (Q.mfeA < hi)]; print(f"   хід у наш бік {lo}–{hi if hi < 99 else '…'} ATR: {100*len(g)/len(Q):.0f}% угод")
    print("Стоп за піком (не 2 ATR від входу): частка угод, що НЕ вибиває до найкращої точки, при стопі пік + k ATR:")
    for k in (0.1, 0.25, 0.5, 1.0):
        ok = ((Q.maeA - Q.gapA) < k).mean(); print(f"   пік + {k} ATR: не вибиває {100*ok:.0f}% (середня відстань стопу від входу {np.mean(Q.gapA + k):.2f} ATR)")
