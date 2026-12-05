"""READ-ONLY. ЯК ПІДНЯТИ ЧАСТКУ ВИГРАШНИХ І ЗМЕНШИТИ ПРОСАДКУ СВІНГ (05.12.2026, власниця: «шукай далі, як підняти вінрейт»). Записано ДО запуску. ГІПОТЕЗА.
ДАНІ: swmfe_trades.csv (СВІНГ, 42 монети, 2022-02…2026-11; r — результат у R з комісією; mfe — найбільший плюс до виходу; ознаки на момент входу).
A. ЦІНА ВИЩОГО ВІНРЕЙТУ: ціль k ∈ {1; 1,5; 2; 3; 4; 6}R (як зараз) — якщо mfe ≥ k, угода виграла k (мінус комісія), інакше результат як був (наближення: порядок усередині бару невідомий);
   «половину на kR, решта як є» для k ∈ {1; 2}. Показуємо: частка виграшних, $ на угоду, усього, найбільше падіння, по роках.
B. ЧЕСНИЙ ПОШУК «ДЕ СВІНГ ПРОГРАЄ» (навчання 2022–2024 → перевірка 2025–2026, яких пошук не бачить): ознаки — тип входу × бік, монета, день тижня, 4-годинний блок доби,
   п'ятірки (межі з навчання) для: зміна ціни за 6/18/42/180 барів у бік угоди, ATR%, відстань від MA200 в ATR, RSI, обсяг до середнього, положення в діапазоні, BTC за 7 днів у бік угоди.
   Кандидат = на навчанні n ≥ 150 і ≤ −$0,50 на угоду. «ПІДТВЕРДЖЕНО» = на перевірці і 2025, і 2026 у мінусі (n ≥ 30 у кожному) і загалом гірше за решту.
   Для підтверджених — рахунок 2025–2026 «як є / без них» (угод, $, виграшних, падіння).
Використання: winrate_lab.py SW_TRADES"""
import sys
import numpy as np, pandas as pd
S = pd.read_csv(sys.argv[1]); S["fee"] = 0.001 / S.risk_pct; S["u"] = 10 * S.r; S["t_out"] = S.ts + 14400 + S.hold * 14400; pr = lambda *a: print(*a, flush=True)


def acc(u, t):
    u, t = np.asarray(u, float), np.asarray(t, float); o = np.argsort(t); e = np.cumsum(u[o]); return u.sum(), (e - np.maximum.accumulate(e)).min()


pr(f"СВІНГ {len(S)} угод; як зараз: виграшних {100*(S.r > 0).mean():.0f}%, ${S.u.mean():+.2f} на угоду")
pr("\nA. ЦІНА ВИЩОГО ВІНРЕЙТУ (ціль ближче)")
for k in (1, 1.5, 2, 3, 4, 6):
    R = np.where(S.mfe >= k, k - S.fee, S.r) if k < 6 else S.r.to_numpy(); u = 10 * R; tot, dd = acc(u, S.t_out)
    pr(f"  ціль {k}R: виграшних {100*(R > 0).mean():.0f}% · ${u.mean():+.2f} на угоду · усього ${tot:+,.0f} · падіння ${dd:,.0f} · по роках ".replace(",", " ") + " ".join(f"{y}:{u[S.y == y].mean():+.2f}" for y in sorted(S.y.unique())))
for k in (1, 2):
    R = np.where(S.mfe >= k, 0.5 * (k - S.fee) + 0.5 * S.r, S.r); u = 10 * R; tot, dd = acc(u, S.t_out)
    pr(f"  половину на {k}R, решта як є: виграшних {100*(R > 0).mean():.0f}% · ${u.mean():+.2f} · усього ${tot:+,.0f} · падіння ${dd:,.0f}".replace(",", " "))

pr("\nB. ДЕ СВІНГ ПРОГРАЄ: навчання 2022–2024 → перевірка 2025–2026")
S["blk"] = (S.hour // 4) * 4; S["sigside"] = S.sig + np.where(S.side > 0, " LONG", " SHORT")
for c in ("ret6", "ret18", "ret42", "ret180", "btc7"): S[c + "_s"] = S[c] * S.side
TR, TE = S[S.y <= 2024], S[S.y >= 2025]
NUM = {"ret6_s": "зміна за 6 барів у бік угоди", "ret18_s": "зміна за 18 барів у бік угоди", "ret42_s": "зміна за 42 бари у бік угоди", "ret180_s": "зміна за 180 барів у бік угоди",
       "atr_pct": "ATR%", "dist200": "відстань від MA200 (ATR)", "rsi": "RSI", "volx": "обсяг до середнього", "rpos": "положення в діапазоні", "btc7_s": "BTC за 7 днів у бік угоди"}
CAT = {"sigside": "тип входу і бік", "sym": "монета", "dow": "день тижня (0 = пн)", "blk": "4-годинний блок (UTC)"}
cands = []
for c, nm in CAT.items():
    for v, g in TR.groupby(c):
        if len(g) >= 150 and g.u.mean() <= -0.5: cands.append((f"{nm} = {v}", lambda x, c=c, v=v: x[c] == v))
for c, nm in NUM.items():
    qs = np.nanquantile(TR[c], [0.2, 0.4, 0.6, 0.8])
    edges = [-np.inf, *qs, np.inf]
    for i in range(5):
        lo, hi = edges[i], edges[i + 1]; f = lambda x, c=c, lo=lo, hi=hi: (x[c] > lo) & (x[c] <= hi); g = TR[f(TR)]
        if len(g) >= 150 and g.u.mean() <= -0.5: cands.append((f"{nm} у {i + 1}-й п'ятірці ({lo:.3g}…{hi:.3g})", f))
pr(f"  кандидатів з навчання: {len(cands)}")
ok = []
for nm, f in cands:
    a, b = TR[f(TR)], TE[f(TE)]; r = TE[~f(TE)]
    y5, y6 = b[b.y == 2025], b[b.y == 2026]
    good = len(y5) >= 30 and len(y6) >= 30 and y5.u.mean() < 0 and y6.u.mean() < 0 and b.u.mean() < r.u.mean()
    ok += [(nm, f)] if good else []
    pr(f"  {nm:62s} навчання {a.u.mean():+.2f} ({len(a)}) → перевірка {b.u.mean():+.2f} ({len(b)}; 2025 {y5.u.mean():+.2f}, 2026 {y6.u.mean():+.2f}) · решта {r.u.mean():+.2f} · виграшних {100*(b.u > 0).mean():.0f}%" + ("   <<< ПІДТВЕРДЖЕНО" if good else ""))
pr("\n  ПІДТВЕРДЖЕНО: " + ("; ".join(n for n, _ in ok) if ok else "НІЧОГО"))
if ok:
    m = np.zeros(len(TE), bool)
    for _, f in ok: m |= f(TE).to_numpy()
    for lab, Z in (("2025–2026 як є", TE), ("2025–2026 без них", TE[~m])):
        tot, dd = acc(Z.u, Z.t_out); pr(f"  {lab:20s}: угод {len(Z)} · виграшних {100*(Z.u > 0).mean():.0f}% · ${Z.u.mean():+.2f} на угоду · усього ${tot:+,.0f} · падіння ${dd:,.0f}".replace(",", " "))
