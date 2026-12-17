"""Повторний вхід після стопа СВІНГу (прохання власниці 17.12.2026: XAU/XAG — «винесли стопи на дивергенції, а далі ціна піде в правильному напрямку; офіс має бачити і не боятись дати сигнал знову»).
Як E2 (журнал CI), але на 1h-свічках і з поділом за тим, чи була протилежна дивергенція CVD перед першим входом. Записано ДО запуску; ГІПОТЕЗА.
Після стопа угоди СВІНГу (стоп 3×ATR4h, ціль 6R, ≤60 барів 4h; та сама монета/напрям) протягом W год шукаємо 1h-закриття назад за рівнем L:
  L = «ціна першого входу» (варіант IN) або «рівень стопа» (варіант SL). Повторний вхід — за цим закриттям; стоп — найдальша точка після стопа ± 0,1×ATR4h; ціль — початкова ціль; утримання до 10 діб.
Ризик $10 на новий стоп; комісія 0,15%. Порівняння: з протилежною дивергенцією CVD 1h за 24 год до першого входу / без. 2022–24 | 2025–26."""
import numpy as np, pandas as pd, sys, pickle
X = pd.read_csv(sys.argv[1]); H = pickle.load(open(sys.argv[2], "rb")); SW = pd.read_csv(sys.argv[3])
D1 = {}
for (s, tf), a in H.items():
    if tf != "1h": continue
    df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True); D1[s + "USDT"] = df
SW = SW.assign(te=SW.ts + 14400)
X = X.merge(SW[["sym", "te", "atr_pct"]], on=["sym", "te"], how="left")
rows = []
for r in X.itertuples():
    if r.R > -0.9: continue                                                  # лише угоди, що закрились стопом
    df = D1.get(r.sym)
    if df is None or not r.atr_pct == r.atr_pct: continue
    t, h, l, c = df.t.to_numpy(), df.h.to_numpy(), df.l.to_numpy(), df.c.to_numpy(); i0 = np.searchsorted(t, r.te)
    if i0 >= len(t): continue
    e = df.o.iloc[i0]; A = r.atr_pct * e; sd = r.side; slp = e - sd * 3 * A; tp = e + sd * 18 * A
    k = None
    for j in range(i0, min(len(t), i0 + 240)):
        if (l[j] <= slp) if sd > 0 else (h[j] >= slp): k = j; break
    if k is None: continue
    for var, lvl in (("IN", e), ("SL", slp)):
        for W in (24, 72):
            ext = h[k] if sd < 0 else l[k]; ent = None
            for j in range(k + 1, min(len(t) - 1, k + 1 + W)):
                ext = max(ext, h[j]) if sd < 0 else min(ext, l[j])
                if (c[j] < lvl) if sd < 0 else (c[j] > lvl): ent = j; break
            if ent is None: continue
            e2 = c[ent]; sl2 = ext + sd * -1 * 0.1 * A if sd < 0 else ext - 0.1 * A
            sl2 = ext + 0.1 * A if sd < 0 else ext - 0.1 * A; rk = abs(e2 - sl2)
            if rk <= 0 or rk / e2 > 0.3: continue
            res = None
            for j in range(ent + 1, min(len(t), ent + 241)):
                if (h[j] >= sl2) if sd < 0 else (l[j] <= sl2): res = -1.0; break
                if (l[j] <= tp) if sd < 0 else (h[j] >= tp): res = abs(tp - e2) / rk; break
            if res is None: jj = min(len(t) - 1, ent + 240); res = sd * (c[jj] - e2) / rk
            rows.append(dict(sym=r.sym, side=sd, yr=r.yr, o1=r.o1, var=var, W=W, u=10 * (res - 0.0015 * e2 / rk), rr=rk / (3 * A), hrs=ent - k))
Q = pd.DataFrame(rows); Q["per"] = np.where(Q.yr <= 2024, "A", "B")
print("стопів СВІНГу:", int((X.R <= -0.9).sum()))
for var in ("IN", "SL"):
    for W in (24, 72):
        q = Q[(Q["var"] == var) & (Q.W == W)]
        for sd, nm in ((-1, "SHORT"), (1, "LONG"), (0, "усі")):
            z = q if sd == 0 else q[q.side == sd]
            for o, on in ((None, "усі"), (True, "після протилеж. CVD"), (False, "без неї")):
                y = z if o is None else z[z.o1 == o]
                if len(y) < 15: continue
                print(f"{var} {W:>2}год {nm:5} {on:20} n={len(y):5} ${y.u.mean():+.2f} у плюсі {100*(y.u>0).mean():.0f}% | 22–24 ${y[y.per=='A'].u.mean():+.2f} | 25–26 ${y[y.per=='B'].u.mean():+.2f} | стоп повторного входу (частка першого) {y.rr.median():.2f} | через {y.hrs.median():.0f} год | сума ${y.u.sum():+,.0f}")
Q.to_csv(sys.argv[4], index=False)
