"""READ-ONLY. ПІСЛЯ TAKE PROFIT: що робити, коли ціна дійшла до цілі, повернулась і знову пішла (01.12.2026, питання власниці: ADA і SOL LONG 29.11 — ціль, повернення майже до входу,
потім рух набагато вище цілі; «скільки разів могли зайти в лонг, у шорт і знову в лонг — це має робити аналітик»). Записано ДО запуску. ГІПОТЕЗА (наша автоматизація).
УГОДИ: сигнали ІНТРАДЕЙ (td_signals.py, 12 монет, 2024–2026: вхід, Stop Loss, Take Profit — як наживо), 15-хвилинки Binance. Лише угоди, що дійшли до Take Profit до Stop Loss за 48 год.
D = |Take Profit − вхід| (відстань до цілі). Усе дзеркально для SHORT. Ризик $10 на кожен вхід, комісія 0,10%. Спірна свічка — стоп першим.
ВАРІАНТИ (від моменту Take Profit; «як зараз» = усе закрито на цілі):
  V1 ЗАЛИШИТИ ПОЛОВИНУ: на цілі закрити половину; Stop Loss решти — у вхід; друга ціль — ціль + D; до 48 год. Рахуємо різницю з «усе закрити».
  V2 ЗАЛИШИТИ ПОЛОВИНУ, Stop Loss решти на півдорозі (вхід + D/2); друга ціль — ціль + D; до 48 год.
  V3 ПОВТОРНИЙ ВХІД НА ВІДКАТІ: протягом 48 год ціна повернулась нижче вхід + D/2 (пів дороги назад), потім перша 15-хвилинка закрилась вище максимуму попередньої —
     вхід за закриттям; Stop Loss — мінімум відкату − 0,1 ATR(15хв, 14); Take Profit: V3a — максимум, якого досягли після першої цілі; V3b — ціль + D. До 48 год. Stop Loss від 0,2% до 5% ціни.
     Якщо до відкату ціна пішла вище ціль + D — пропуск («пішла без нас»).
  V4 SHORT ПІСЛЯ ЦІЛІ: протягом 24 год 15-хвилинка закрилась назад нижче рівня цілі — SHORT за закриттям; Stop Loss — максимум після цілі + 0,1 ATR; Take Profit — вхід першої угоди. До 24 год.
  V5 ПОВТОРНИЙ ВХІД ПІСЛЯ V4: якщо V4 дійшов до своєї цілі (ціна повернулась до входу) — знову LONG як V3 (Stop Loss під мінімумом, Take Profit — максимум після першої цілі).
  V6 ДРУГИЙ ПРОБІЙ РІВНЯ ЦІЛІ (доповнення власниці: «ціль — це рівень; прошили, спустились під нього, знову підійшли — має бути логіка»):
     протягом 48 год після цілі 15-хвилинка закрилась НИЖЧЕ рівня цілі (не втримали), потім перша 15-хвилинка закрилась знову ВИЩЕ рівня цілі —
     LONG за закриттям; Stop Loss — мінімум між цими двома моментами − 0,1 ATR; Take Profit: V6a — ціль + D; V6b — максимум, якого досягли після першої цілі (якщо вище входу на ≥ 1R, інакше ціль + D). До 48 год.
     Stop Loss від 0,2% до 5% ціни. Окремо: як часто ціна вертається під рівень і як часто пробиває його вдруге.
«ПРАЦЮЄ» = плюс у кожному році (2024, 2025, 2026; n ≥ 30 у році) І t ≥ 2 загалом (середнє / похибка; додано ДО запуску на реальних даних, бо на випадковому
  блуканні з тим самим кодом «плюс у кожному році» пройшли V1 і V3b — розкид великих R дуже широкий); для V1/V2 — це і є різниця з «усе закрити». Окремо: як часто після цілі ціна йде далі ще на D (без повернення / з поверненням).
ДОПОВНЕННЯ 1 (01.12.2026, власниця: «такі ситуації не лише в інтрадеї, а й у свінгу»). Записано ДО запуску. Ті самі варіанти V1–V6 для СВІНГ (42 монети, 2021–2026,
  угоди з signal_life_lab: Stop Loss 3 ATR, Take Profit 6R), на ГОДИННИХ свічках; вікна: «48 год» → 10 діб (240 год), «24 год» → 3 доби (72 год); ATR — 14 годин.
  Перемикачі: ATP_FILE (файл свічок), ATP_W48, ATP_W24 (у барах), ATP_NAME (назва стратегії).
Використання: after_tp_lab.py CANDLES_DIR TD_SIG.csv"""
import sys
import numpy as np, pandas as pd
import os
CD, SIG = sys.argv[1], sys.argv[2]; FEE = 0.001; W48 = int(os.getenv("ATP_W48", "192")); W24 = int(os.getenv("ATP_W24", "96")); FILE = os.getenv("ATP_FILE", "15m.csv"); NAME = os.getenv("ATP_NAME", "ІНТРАДЕЙ")
S = pd.read_csv(SIG); rows = []; stats = []


def run(H, L, C, i0, i1, e, sl, tp):
    """LONG-координати. → (R, вихід_i). Стоп першим."""
    risk = e - sl
    for j in range(i0, min(i1, len(C))):
        if L[j] <= sl: return -1.0, j
        if H[j] >= tp: return (tp - e) / risk, j
    j = min(i1, len(C)) - 1; return (C[j] - e) / risk, j


for sym, G in S.groupby("sym"):
    try: d = pd.read_csv(f"{CD}/{sym}/{FILE}", usecols=["open_time", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float); h0, l0, c0 = (d[k].to_numpy(float) for k in ("high", "low", "close"))
    pc = np.r_[c0[0], c0[:-1]]; A0 = pd.Series(np.maximum(h0 - l0, np.maximum(abs(h0 - pc), abs(l0 - pc)))).rolling(14).mean().to_numpy()
    for q in G.itertuples(index=False):
        sd = int(q.side); i0 = int(np.searchsorted(t, q.ts))
        if i0 >= len(t) - W48 * 3 or abs(t[i0] - q.ts) > (t[1] - t[0] if len(t) > 1 else 900): continue
        H, L, C = (h0, l0, c0) if sd > 0 else (-l0, -h0, -c0); e, sl, tp = q.e * sd, q.sl * sd, q.tp * sd
        if e - sl <= 0 or tp - e <= 0: continue
        R0, k = run(H, L, C, i0, i0 + W48, e, sl, tp)
        if not (H[k] >= tp and L[k] > sl): continue                                  # лише ті, що дійшли до цілі
        y = pd.Timestamp(t[i0], unit="s").year; D = tp - e; risk = e - sl; fee0 = FEE * q.e / risk
        # як далі пішла ціна
        win = slice(k + 1, k + 1 + W48); hi_after = H[win].max() if k + 1 < len(H) else tp; back = (L[win] <= e + D / 2).any()
        stats.append((y, hi_after >= tp + D, back))
        out = {}
        # V1, V2: залишити половину
        for nm, st in (("V1", e), ("V2", e + D / 2)):
            Rr, _ = run(H, L, C, k + 1, k + 1 + W48, tp, st, tp + D)          # R відносно ризику (tp − st)
            rr = Rr * (tp - st) / risk                                       # у R першої угоди
            out[nm] = 10 * 0.5 * (rr - 0.0)                                  # різниця з «усе закрити на цілі» (половина позиції замість закриття)
        # V3: відкат і повторний вхід
        top = tp; lo = np.inf; pulled = False; ent = None
        for j in range(k + 1, min(len(C), k + 1 + W48)):
            top = max(top, H[j])
            if not pulled and top >= tp + D: break
            if L[j] <= e + D / 2: pulled = True
            if pulled: lo = min(lo, L[j])
            if pulled and j > k + 1 and C[j] > H[j - 1]:
                ent = j; break
        if ent is not None and A0[ent] > 0:
            ee = C[ent]; ss = lo - 0.1 * A0[ent]; rp = (ee - ss) / abs(ee)
            if ss < ee and 0.002 <= rp <= 0.05:
                for nm, tt in (("V3a", max(top, ee + (ee - ss))), ("V3b", tp + D)):
                    if tt > ee:
                        Rv, _ = run(H, L, C, ent + 1, ent + 1 + W48, ee, ss, tt); out[nm] = 10 * (Rv - FEE / rp)
        # V4: SHORT після цілі; V5 — знову LONG
        top4 = tp; s_ent = None
        for j in range(k + 1, min(len(C), k + 1 + W24)):
            top4 = max(top4, H[j])
            if C[j] < tp: s_ent = j; break
        if s_ent is not None and A0[s_ent] > 0:
            ee = C[s_ent]; ss = top4 + 0.1 * A0[s_ent]; rp = (ss - ee) / abs(ee)
            if ee > e and 0.002 <= rp <= 0.05:
                # SHORT у LONG-координатах: дзеркалимо
                r_ = None; jx = None
                for j in range(s_ent + 1, min(len(C), s_ent + 1 + W24)):
                    if H[j] >= ss: r_ = -1.0; jx = j; break
                    if L[j] <= e: r_ = (ee - e) / (ss - ee); jx = j; break
                if r_ is None: jx = min(len(C), s_ent + 1 + W24) - 1; r_ = (ee - C[jx]) / (ss - ee)
                out["V4"] = 10 * (r_ - FEE / rp)
                if r_ > 0 and L[jx] <= e and A0[jx] > 0:                          # дійшли до входу — знову LONG
                    lo5 = L[s_ent:jx + 1].min(); ee5 = e; ss5 = lo5 - 0.1 * A0[jx]; rp5 = (ee5 - ss5) / abs(ee5)
                    if ss5 < ee5 and 0.002 <= rp5 <= 0.05:
                        R5, _ = run(H, L, C, jx + 1, jx + 1 + W48, ee5, ss5, max(top4, ee5 + (ee5 - ss5))); out["V5"] = 10 * (R5 - FEE / rp5)
        # V6: другий пробій рівня цілі
        f = None; g = None; top6 = tp
        for j in range(k + 1, min(len(C), k + 1 + W48)):
            if f is None:
                top6 = max(top6, H[j])
                if C[j] < tp: f = j
            elif C[j] > tp: g = j; break
        out["_under"] = f is not None; out["_rebreak"] = g is not None
        if g is not None and A0[g] > 0:
            ee = C[g]; ss = L[f:g + 1].min() - 0.1 * A0[g]; rp = (ee - ss) / abs(ee)
            if ss < ee and 0.002 <= rp <= 0.05:
                for nm, tt in (("V6a", tp + D), ("V6b", top6 if top6 >= ee + (ee - ss) else tp + D)):
                    Rv, _ = run(H, L, C, g + 1, g + 1 + W48, ee, ss, tt); out[nm] = 10 * (Rv - FEE / rp)
        rows.append(dict(sym=sym, y=y, side=sd, base=10 * (R0 - fee0), **out))
X = pd.DataFrame(rows); St = pd.DataFrame(stats, columns=["y", "further", "back"]); ys = sorted(X.y.unique())
months = max(1.0, (S.ts.max() - S.ts.min()) / 86400 / 30.4)
print(f"{NAME}, угоди, що дійшли до Take Profit: {len(X)} ({len(X)/months:.0f} на місяць). «Як зараз» (усе закрито на цілі): ${X.base.mean():+.2f} на угоду.")
print(f"Після цілі за 48 год ціна пройшла ще стільки ж (ціль + D): {100*St.further.mean():.0f}% · поверталась на пів дороги до входу: {100*St.back.mean():.0f}% · "
      f"і повернулась, і потім пройшла ціль + D: {100*(St.further & St.back).mean():.0f}%")
print(f"Рівень цілі: за 48 год 15-хвилинка закрилась назад під ним у {100*X._under.mean():.0f}% угод; з них знову закрилась вище (другий пробій) — {100*X[X._under]._rebreak.mean():.0f}%")
NM = {"V1": "V1 залишити половину, Stop Loss у вхід (різниця з «усе закрити»)", "V2": "V2 залишити половину, Stop Loss на півдорозі (різниця)",
      "V3a": "V3a повторний LONG на відкаті, ціль — максимум після цілі", "V3b": "V3b повторний LONG на відкаті, ціль — ціль + D",
      "V4": "V4 SHORT, коли ціна закрилась назад під ціллю", "V5": "V5 після V4 — знову LONG від входу",
      "V6a": "V6a другий пробій рівня цілі, ціль — ціль + D", "V6b": "V6b другий пробій рівня цілі, ціль — максимум після цілі"}
found = []
for c, nm in NM.items():
    if c not in X: continue
    z = X[X[c].notna()]; by = [(y, z[z.y == y][c]) for y in ys]
    tt = z[c].mean() / (z[c].std() / np.sqrt(len(z))) if len(z) > 2 and z[c].std() > 0 else 0.0
    ok = all(len(v) >= 30 and v.mean() > 0 for _, v in by) and tt >= 2
    print(f"  {nm:70s} n={len(z):4d} ({100*len(z)/len(X):3.0f}% угод з ціллю, {len(z)/months:4.1f}/міс) · ${z[c].mean():+.2f} на вхід (t={tt:.1f}) · за місяць {z[c].sum()/months:+.0f} $ · по роках: "
          + " | ".join(f"{y}: {v.mean():+.2f} ({len(v)})" for y, v in by) + ("   <<< ПРАЦЮЄ" if ok else ""))
    if ok: found.append(nm)
print("\nПРАЦЮЄ (плюс у кожному році): " + ("; ".join(found) if found else "НІЧОГО"))
