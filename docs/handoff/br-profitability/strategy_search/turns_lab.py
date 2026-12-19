"""Де і коли розвертається ціна в наших угодах (СВІНГ, 2022–26, 44 монети). Записано ДО запуску. ГІПОТЕЗА.
Точка розвороту = найкраща ціна угоди (MFE) у тих, що НЕ дійшли до тейку і розвернулись (≥ +0,5R, потім стоп/час). Точка стопу = година, коли вибило.
Контроль — усі інші години тих самих угод. Порівнюємо: година (Київ), день тижня; відстань найкращої ціни до рівнів (учорашній макс/мін, тижневий, азійська сесія сьогодні,
вершини/дна 4h за 30 днів, кругле число) в ATR. Закономірність = частка в контролі і в розворотах відрізняється ≥ 1,3 раза І так само в 2022–24 і 2025–26."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); SW = pd.read_csv(sys.argv[2])
KY = 2 * 3600   # Київ взимку UTC+2 (наближення)
D = {}
for (s, tf), a in H.items():
    if tf != "1h": continue
    d = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    t = d.t.to_numpy().astype(np.int64); h, l, c, o = (d[k].to_numpy() for k in ("h","l","c","o"))
    g = d.groupby(d.t // 14400 * 14400).agg(t=("t","first"), h=("h","max"), l=("l","min"), c=("c","last")).reset_index(drop=True)
    pc = np.r_[g.c.iloc[0], g.c.to_numpy()[:-1]]; A4 = pd.Series(np.maximum(g.h - g.l, np.maximum(abs(g.h - pc), abs(g.l - pc)))).rolling(14).mean().to_numpy()
    gh, gl = g.h.to_numpy(), g.l.to_numpy(); n4 = len(gh)
    p4h = np.array([i for i in range(3, n4 - 3) if gh[i] == gh[i-3:i+4].max()]); p4l = np.array([i for i in range(3, n4 - 3) if gl[i] == gl[i-3:i+4].min()])
    dh = d.groupby(d.t // 86400).h.max(); dl = d.groupby(d.t // 86400).l.min(); wk = (d.t // 86400 + 3) // 7
    wh = d.groupby(wk).h.max(); wl = d.groupby(wk).l.min()
    D[s if s.endswith("USDT") else s + "USDT"] = dict(t=t, h=h, l=l, c=c, o=o, g4t=g.t.to_numpy().astype(np.int64), A4=A4, gh=gh, gl=gl, p4h=p4h, p4l=p4l, dh=dh, dl=dl, wh=wh, wl=wl)
def levels(X, k, sd):
    """Рівні, відомі на годину k, у бік угоди (для SHORT — нижче, бо найкраща ціна — мінімум)."""
    t = X["t"][k]; day = t // 86400; w = (day + 3) // 7; i4 = int(np.searchsorted(X["g4t"], t)) - 1
    L = {}
    L["вчора"] = X["dl"].get(day - 1, np.nan) if sd < 0 else X["dh"].get(day - 1, np.nan)
    L["тиждень"] = X["wl"].get(w - 1, np.nan) if sd < 0 else X["wh"].get(w - 1, np.nan)
    a0 = int(np.searchsorted(X["t"], day * 86400)); a1 = min(k, int(np.searchsorted(X["t"], day * 86400 + 8 * 3600)))
    L["азія"] = (X["l"][a0:a1].min() if sd < 0 else X["h"][a0:a1].max()) if a1 > a0 and t >= day * 86400 + 8 * 3600 else np.nan
    P = X["p4l"] if sd < 0 else X["p4h"]; P = P[(P <= i4 - 3) & (P >= i4 - 180)]
    L["піки4h"] = (X["gl"][P] if sd < 0 else X["gh"][P]) if len(P) else np.array([np.nan])
    return L, X["A4"][max(i4, 0)]
def near(X, k, sd, px):
    L, A = levels(X, k, sd)
    if not A > 0: return None
    out = {}
    for nm, v in L.items():
        v = np.atleast_1d(v); v = v[~np.isnan(v)]; out[nm] = np.min(np.abs(v - px)) / A if len(v) else np.nan
    st = 10 ** (np.floor(np.log10(px)) - 1) * 5; out["кругле"] = abs(px - np.round(px / st) * st) / A
    return out
rows = []
for r in SW.itertuples():
    X = D.get(r.sym)
    if X is None: continue
    t = X["t"]; k0 = int(np.searchsorted(t, r.ts)); sd = int(r.side)
    if k0 < 800 or k0 + 240 >= len(t): continue
    e = X["o"][k0]; R = e * float(r.risk_pct); sl = e - sd * R; tp = e + sd * 6 * R
    best = e; kb = k0; ex = None; why = "TIME"
    for j in range(k0, k0 + 240):
        if (X["h"][j] >= sl) if sd < 0 else (X["l"][j] <= sl): ex = j; why = "SL"; break
        if (X["l"][j] <= tp) if sd < 0 else (X["h"][j] >= tp): ex = j; why = "TP"; break
        if (X["l"][j] < best) if sd < 0 else (X["h"][j] > best): best = X["l"][j] if sd < 0 else X["h"][j]; kb = j
    ex = ex if ex is not None else k0 + 239; mfe = sd * (best - e) / R
    yr = pd.to_datetime(r.ts, unit="s").year; per = "22–24" if yr <= 2024 else "25–26"
    # контроль: кожна 3-тя година угоди, найкраща ціна саме цієї години
    for j in range(k0 + 1, ex, 3):
        px = X["l"][j] if sd < 0 else X["h"][j]; nz = near(X, j, sd, px)
        if nz: rows.append(dict(kind="контроль", per=per, hr=((X["t"][j] + KY) // 3600) % 24, dow=((X["t"][j] + KY) // 86400 + 3) % 7, **nz))
    if why != "TP" and mfe >= 0.5 and kb > k0:
        nz = near(X, kb, sd, best)
        if nz: rows.append(dict(kind="розворот", per=per, hr=((X["t"][kb] + KY) // 3600) % 24, dow=((X["t"][kb] + KY) // 86400 + 3) % 7, mfe=mfe, **nz))
    if why == "SL":
        rows.append(dict(kind="стоп", per=per, hr=((X["t"][ex] + KY) // 3600) % 24, dow=((X["t"][ex] + KY) // 86400 + 3) % 7))
Z = pd.DataFrame(rows); C = Z[Z.kind == "контроль"]; T = Z[Z.kind == "розворот"]; SLz = Z[Z.kind == "стоп"]
print(f"розворотів (було ≥ +0,5R, тейк не взяли): {len(T)} · стопів {len(SLz)} · контрольних годин {len(C)}")
print(f"як далеко заходили перед розворотом (R): медіана {T.mfe.median():.2f} · 1–2R {100*((T.mfe>=1)&(T.mfe<2)).mean():.0f}% · 2–3R {100*((T.mfe>=2)&(T.mfe<3)).mean():.0f}% · 3R+ {100*(T.mfe>=3).mean():.0f}%")
print("\nБІЛЯ РІВНЯ (≤ 0,1 ATR): частка розворотів / контроль → у скільки разів · (22–24 | 25–26)")
for nm in ("вчора", "тиждень", "азія", "піки4h", "кругле"):
    f = lambda q: (q[nm] <= 0.1).mean()
    a, b = f(T), f(C); a1, b1 = f(T[T.per == "22–24"]), f(C[C.per == "22–24"]); a2, b2 = f(T[T.per == "25–26"]), f(C[C.per == "25–26"])
    print(f"  {nm:<8} {100*a:5.1f}% / {100*b:5.1f}% → ×{a/b:.2f}  ({a1/b1:.2f} | {a2/b2:.2f})")
anyl = lambda q: (q[["вчора", "тиждень", "азія", "піки4h"]].min(axis=1) <= 0.1).mean()
print(f"  будь-який (крім круглого) {100*anyl(T):.1f}% / {100*anyl(C):.1f}% → ×{anyl(T)/anyl(C):.2f}")
for nm, Q in (("РОЗВОРОТ", T), ("СТОП", SLz)):
    print(f"\n{nm} за годиною (Київ): частка / контроль → разів (22–24 | 25–26); показую ≥ ×1,3 або ≤ ×0,77")
    for hr in range(24):
        f = lambda q, c: (q.hr == hr).mean() / max((c.hr == hr).mean(), 1e-9)
        x, x1, x2 = f(Q, C), f(Q[Q.per == "22–24"], C[C.per == "22–24"]), f(Q[Q.per == "25–26"], C[C.per == "25–26"])
        if x >= 1.3 or x <= 0.77: print(f"  {hr:02d}:00  ×{x:.2f} ({x1:.2f} | {x2:.2f}) {'СТІЙКО' if (x1 >= 1.3 and x2 >= 1.3) or (x1 <= 0.77 and x2 <= 0.77) else ''}")
    print(f"{nm} за днем:", " · ".join(f"{d_} ×{(Q.dow == i).mean() / (C.dow == i).mean():.2f}" for i, d_ in enumerate(["пн","вт","ср","чт","пт","сб","нд"])))
