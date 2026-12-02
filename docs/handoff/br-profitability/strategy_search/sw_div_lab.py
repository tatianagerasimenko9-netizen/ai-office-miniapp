"""READ-ONLY. СВІНГ ВІДКРИТИЙ, А НА 4 ГОДИНАХ З'ЯВИЛАСЬ ДИВЕРГЕНЦІЯ ПРОТИ УГОДИ — ТРИМАТИ ЧИ ЗАКРИТИ ПОЛОВИНУ? (02.12.2026, власниця: «перевір спочатку, що робити,
тримати чи закрити половину»). Записано ДО запуску. ГІПОТЕЗА.
ДИВЕРГЕНЦІЯ — як у тихому журналі office_td/shadow_div.py (ЗОВНІШНЄ означення; журнал AZ, BA): RSI(14) на 4-годинних барах (з годинних), пивот = екстремум серед 3 барів з
  обох боків (видно після закриття 3-го бару), попередній пивот того самого типу — сусідній і не далі 60 барів.
  Проти LONG: звичайна ведмежа (ціна вищий максимум, RSI нижчий) і прихована ведмежа (ціна нижчий максимум, RSI вищий). Проти SHORT — дзеркально (бичачі на мінімумах).
УГОДИ: СВІНГ, 42 монети, 2021–2026 (sw_tp_prep.py: вхід, Stop Loss 3 ATR, Take Profit 6R, до 10 діб), годинні свічки, стоп першим у спірній годині; ризик $10, комісія 0,10%.
ПОДІЯ: ПЕРША дивергенція проти угоди (окремо звичайна і прихована), що стала видимою, поки угода відкрита. Дія — за закриттям 4-годинного бару, на якому її стало видно.
ВАРІАНТИ: V0 тримати (як зараз) · V1 закрити все · V2 закрити половину · V3 якщо угода в плюсі — Stop Loss у беззбиток, інакше нічого · V4 закрити половину + решті Stop Loss у беззбиток (якщо в плюсі).
  Окремо для випадків «угода в плюсі» і «угода в мінусі» на момент дивергенції.
КОНТРОЛЬ: та сама дія у випадкову годину тієї самої угоди (зерно 7) — щоб відрізнити ефект дивергенції від «закривати раніше взагалі» (раніше: ранні виходи гірші, журнал M, O, Q, CZ).
«КРАЩЕ ЗА ТРИМАТИ» = більше $ за V0 у кожному році з n ≥ 50, t ≥ 2 (парна різниця з V0) І t ≥ 2 для різниці з випадковим контролем.
«ГІРШЕ» (тримати правильно) = менше за V0 у кожному році і t ≤ −2.
ДОПОВНЕННЯ (після прогону на випадковому блуканні, ДО реальних даних): 1) контрольна година — випадкова година тієї самої угоди з ТИМ САМИМ станом (у плюсі / у мінусі),
  бо інакше контроль нечесний; 2) «у кожному році» вимагає ≥ 2 років з n ≥ 50; 3) угоди «з дивергенцією» самі по собі тривають довше (стоп не встиг) — порівняння «з / без» лише описове.
Також: як часто такі угоди доходять до цілі / стопа порівняно з угодами без дивергенції проти.
Використання: sw_div_lab.py CANDLES_1H_DIR SW_SIG.csv"""
import sys
import numpy as np, pandas as pd
CD, SIG = sys.argv[1], sys.argv[2]; FEE = 0.001; H10 = 240; K = 3; LOOK = 60; PER = 14400
S = pd.read_csv(SIG); RNG = np.random.default_rng(7); rows = []; base = []


def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()


def divs(t, h, l, c):
    """→ список (час, коли видно, вид) за 4-годинними барами. Види: RS, HS (на максимумах), RB, HB (на мінімумах)."""
    d = pd.DataFrame({"b": (t // PER) * PER, "h": h, "l": l, "c": c}).groupby("b").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")).reset_index()
    d = d[d.n >= 3].reset_index(drop=True); b, H, L, C = d.b.to_numpy(float), d.h.to_numpy(float), d.l.to_numpy(float), d.c.to_numpy(float); R = rsi(C); out = []
    for typ, x in (("H", H), ("L", L)):
        ext = (pd.Series(x).rolling(2 * K + 1, center=True).max() if typ == "H" else pd.Series(x).rolling(2 * K + 1, center=True).min()).to_numpy()
        piv = [i for i in range(30, len(x) - K) if ext[i] == x[i]]
        for p, q in zip(piv, piv[1:]):
            if q - p > LOOK or not (R[p] > 0 and R[q] > 0): continue
            if typ == "H": k = "RS" if (H[q] > H[p] and R[q] < R[p]) else ("HS" if (H[q] < H[p] and R[q] > R[p]) else None)
            else: k = "RB" if (L[q] < L[p] and R[q] > R[p]) else ("HB" if (L[q] > L[p] and R[q] < R[p]) else None)
            if k: out.append((b[q + K] + PER, k))
    return sorted(out)


def run(H, L, C, j0, j1, e, sl, tp, risk):
    for j in range(j0, j1):
        if L[j] <= sl: return (sl - e) / risk, j
        if H[j] >= tp: return (tp - e) / risk, j
    return (C[j1 - 1] - e) / risk, j1 - 1


def acts(H, L, C, i0, ja, e, sl, tp, risk, r0):
    """Дії за ціною закриття години ja−1 (ja — перша година після закриття 4-годинного бару). → V0..V4 у R."""
    px = C[ja - 1]; now = (px - e) / risk; i1 = i0 + H10
    rbe = run(H, L, C, ja, i1, e, e, tp, risk)[0] if now > 0 else r0
    return {"V0": r0, "V1": now, "V2": 0.5 * now + 0.5 * r0, "V3": rbe, "V4": 0.5 * now + 0.5 * rbe}, now


for sym, G in S.groupby("sym"):
    try: d = pd.read_csv(f"{CD}/{sym}/1h.csv").drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float); h0, l0, c0 = (d[k].to_numpy(float) for k in ("high", "low", "close")); DV = divs(t, h0, l0, c0)
    dt_ = np.array([x[0] for x in DV]); dk = np.array([x[1] for x in DV])
    for q in G.itertuples(index=False):
        i0 = int(np.searchsorted(t, q.ts))
        if i0 < 1 or i0 + H10 + 2 >= len(t) or abs(t[i0] - q.ts) > 60: continue
        sd = int(q.side); H, L, C = (h0, l0, c0) if sd > 0 else (-l0, -h0, -c0); e, sl, tp = q.e * sd, q.sl * sd, q.tp * sd; risk = e - sl
        if risk <= 0: continue
        fee = FEE * q.e / risk; r0, jx = run(H, L, C, i0, i0 + H10, e, sl, tp, risk); how = "tp" if r0 >= 5.99 else ("sl" if r0 <= -0.999 else "time")
        y = pd.Timestamp(q.ts, unit="s").year; got = set()
        for typ, kinds in (("звичайна", ("RS",) if sd > 0 else ("RB",)), ("прихована", ("HS",) if sd > 0 else ("HB",))):
            m = np.nonzero((dt_ > t[i0]) & (dt_ <= t[jx]) & np.isin(dk, kinds))[0]
            if not len(m): continue
            ja = int(np.searchsorted(t, dt_[m[0]]))
            if ja <= i0 or ja > jx or abs(t[ja] - dt_[m[0]]) > 60: continue
            a, now = acts(H, L, C, i0, ja, e, sl, tp, risk, r0); cand = np.arange(i0 + 1, jx + 1); cand = cand[(C[cand - 1] > e) == (now > 0)]
            jr = int(RNG.choice(cand)) if len(cand) else ja; ac, _ = acts(H, L, C, i0, jr, e, sl, tp, risk, r0)
            rows.append(dict(typ=typ, y=y, plus=now > 0, how=how, **{k: 10 * (v - fee) for k, v in a.items()}, **{k + "c": 10 * (v - fee) for k, v in ac.items()})); got.add(typ)
        base.append(dict(y=y, how=how, u=10 * (r0 - fee), reg="звичайна" in got, hid="прихована" in got))
X = pd.DataFrame(rows); B = pd.DataFrame(base)
print(f"СВІНГ: {len(B)} угод 2021–2026. Ризик $10, комісія 0,10%.")
for nm, z in (("без дивергенції проти", B[~B.reg & ~B.hid]), ("зі звичайною проти", B[B.reg]), ("з прихованою проти", B[B.hid])):
    print(f"  {nm:24s} n={len(z):5d} · до цілі {100*(z.how=='tp').mean():3.0f}% · стоп {100*(z.how=='sl').mean():3.0f}% · за часом {100*(z.how=='time').mean():3.0f}% · ${z.u.mean():+.2f} на угоду")
NM = {"V1": "закрити все", "V2": "закрити половину", "V3": "у плюсі — Stop Loss у беззбиток", "V4": "половину + беззбиток решті"}
found = []
for typ in ("звичайна", "прихована"):
    for gname, Z in (("усі", X[X.typ == typ]), ("угода в плюсі", X[(X.typ == typ) & X.plus]), ("угода в мінусі", X[(X.typ == typ) & ~X.plus])):
        if len(Z) < 100: continue
        ys = [y for y in sorted(Z.y.unique()) if (Z.y == y).sum() >= 50]
        print(f"\n-- {typ} дивергенція проти угоди · {gname}: n={len(Z)} · тримати ${Z.V0.mean():+.2f} на угоду · по роках " + " | ".join(f"{y}: {Z[Z.y == y].V0.mean():+.2f} ({(Z.y == y).sum()})" for y in ys))
        for v, nm in NM.items():
            dd = Z[v] - Z.V0; tt = dd.mean() / (dd.std() / np.sqrt(len(dd))) if dd.std() > 0 else 0.0
            dc = dd - (Z[v + "c"] - Z["V0c"]); tc = dc.mean() / (dc.std() / np.sqrt(len(dc))) if dc.std() > 0 else 0.0
            by = [(Z[Z.y == y][v] - Z[Z.y == y].V0).mean() for y in ys]
            better = len(ys) >= 2 and tt >= 2 and tc >= 2 and all(x > 0 for x in by); worse = len(ys) >= 2 and tt <= -2 and all(x < 0 for x in by)
            mark = "   <<< КРАЩЕ ЗА ТРИМАТИ" if better else ("   (тримати краще)" if worse else "")
            print(f"  {nm:34s} ${Z[v].mean():+.2f} · різниця з «тримати» {dd.mean():+.2f} (t={tt:+.1f}) · у випадкову годину {(Z[v + 'c'] - Z['V0c']).mean():+.2f} (різниця t={tc:+.1f}) · по роках " + " ".join(f"{x:+.2f}" for x in by) + mark)
            if better: found.append(f"{typ} · {gname} · {nm}")
print("\nКРАЩЕ ЗА ТРИМАТИ: " + ("; ".join(found) if found else "НІЧОГО"))
