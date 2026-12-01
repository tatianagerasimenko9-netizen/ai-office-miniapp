"""READ-ONLY. СВІНГ ПО ДНЯХ: коли угода робить найбільший плюс і з якого дня «бовтається без діла» (01.12.2026, питання власниці: «3-й, 5-й, 7-й день — чи є закономірність»).
Записано ДО запуску. ГІПОТЕЗА. Угоди й свічки — як у sw_exit_lab.py (СВІНГ, 42 монети, 2021–2026, 1 год, стоп першим, ризик $10, комісія 0,10%).
СТАТИСТИКА:
  S1 день найбільшого плюсу (1…10) — для всіх угод і окремо для закритих за часом;
  S2 для угод, ще відкритих на початку дня d (d = 1…10): середній плюс зараз і скільки в середньому ще додасть утримання до кінця (результат − плюс на початку дня d);
  S3 «застій»: на початку дня d угода k діб не робила нового максимуму (k = 2, 3, 4) — скільки ще додає утримання.
ВАРІАНТИ (виходу):
  Z2 / Z3 / Z4 — закрити, коли ціна k діб поспіль не оновила найбільший плюс угоди (перевірка щогодини, не раніше 3-ї доби);
  Z3p — те саме для k = 3, але лише якщо угода зараз у плюсі; D5 / D6 / D8 / D9 — закрити на d-й добі (замість 10-ї).
«ПРАЦЮЄ» = краще за «як зараз» у кожному році (n ≥ 100) і t ≥ 2 (парна різниця).
Використання: sw_day_lab.py CANDLES_1H_DIR SW_SIG.csv"""
import sys
import numpy as np, pandas as pd
CD, SIG = sys.argv[1], sys.argv[2]; FEE = 0.001; H10 = 240
S = pd.read_csv(SIG); rows = []; daily = []


def sim(H, L, C, i0, n, e, sl, tp, stall=None, need_plus=False):
    risk = e - sl; peak = -1e9; last_peak = i0; i1 = min(len(C), i0 + n)
    for j in range(i0, i1):
        if L[j] <= sl: return -1.0
        if H[j] >= tp: return (tp - e) / risk
        if H[j] > peak: peak = H[j]; last_peak = j
        if stall and j - i0 >= 72 and j - last_peak >= 24 * stall and (not need_plus or C[j] > e): return (C[j] - e) / risk
    return (C[i1 - 1] - e) / risk


for sym, G in S.groupby("sym"):
    try: d = pd.read_csv(f"{CD}/{sym}/1h.csv").drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float); h0, l0, c0 = (d[k].to_numpy(float) for k in ("high", "low", "close"))
    for q in G.itertuples(index=False):
        i0 = int(np.searchsorted(t, q.ts))
        if i0 < 1 or i0 + H10 + 2 >= len(t) or abs(t[i0] - q.ts) > 60: continue
        sd = int(q.side); H, L, C = (h0, l0, c0) if sd > 0 else (-l0, -h0, -c0); e, sl, tp = q.e * sd, q.sl * sd, q.tp * sd; risk = e - sl
        if risk <= 0: continue
        fee = FEE * q.e / risk; y = pd.Timestamp(q.ts, unit="s").year
        # шлях угоди до кінця
        end = H10 - 1; how = "time"
        for j in range(H10):
            if L[i0 + j] <= sl: end, how = j, "sl"; break
            if H[i0 + j] >= tp: end, how = j, "tp"; break
        r0 = -1.0 if how == "sl" else ((tp - e) / risk if how == "tp" else (C[i0 + end] - e) / risk)
        hh = H[i0:i0 + end + 1]; peak_day = int(np.argmax(hh) // 24) + 1
        run_max = np.maximum.accumulate(hh); last_new = np.zeros(end + 1, int); lp = 0
        for j in range(end + 1):
            if j == 0 or hh[j] > run_max[j - 1]: lp = j
            last_new[j] = lp
        for dd in range(1, 11):
            j = (dd - 1) * 24
            if j > end: break
            now = (C[i0 + j - 1] - e) / risk if j > 0 else 0.0; stall_days = (j - last_new[j]) / 24 if j > 0 else 0
            daily.append((y, dd, now, r0 - now, stall_days))
        out = {"V0": 10 * (r0 - fee)}
        for nm, k, np_ in (("Z2", 2, False), ("Z3", 3, False), ("Z4", 4, False), ("Z3p", 3, True)):
            out[nm] = 10 * (sim(H, L, C, i0, H10, e, sl, tp, stall=k, need_plus=np_) - fee)
        for dd in (5, 6, 8, 9): out[f"D{dd}"] = 10 * (sim(H, L, C, i0, 24 * dd, e, sl, tp) - fee)
        rows.append(dict(y=y, how=how, peak_day=peak_day, **out))
X = pd.DataFrame(rows); Dd = pd.DataFrame(daily, columns=["y", "day", "now", "rest", "stall"]); ys = [y for y in sorted(X.y.unique()) if (X.y == y).sum() >= 100]
print(f"СВІНГ: {len(X)} угод. $ при ризику $10.")
print("S1. День найбільшого плюсу (усі угоди / закриті за часом):")
for dd in range(1, 11):
    print(f"  день {dd:2d}: {100*(X.peak_day == dd).mean():4.1f}% · за часом {100*(X[X.how == 'time'].peak_day == dd).mean():4.1f}%")
print("S2. Угоди, ще відкриті на початку дня d: середній плюс зараз і скільки ще додасть утримання до кінця:")
for dd in range(1, 11):
    z = Dd[Dd.day == dd]
    if len(z): print(f"  день {dd:2d}: відкрито {len(z):5d} · зараз {10*z.now.mean():+6.2f} $ · ще додасть {10*z.rest.mean():+6.2f} $ · по роках: " + " | ".join(f"{y}: {10*z[z.y == y].rest.mean():+.2f}" for y in ys))
print("S3. «Застій»: угода k діб без нового максимуму на початку дня (дні 4–10) — скільки ще додасть утримання:")
z = Dd[Dd.day >= 4]
for k in (0, 1, 2, 3, 4):
    m = (z.stall >= k) & (z.stall < k + 1) if k < 4 else z.stall >= 4
    print(f"  без нового максимуму {k}{'+' if k == 4 else ''} діб: {m.sum():6d} · ще додасть {10*z[m].rest.mean():+6.2f} $")
NM = {"V0": "як зараз (10 діб)", "Z2": "закрити після 2 діб без нового максимуму", "Z3": "закрити після 3 діб без нового максимуму", "Z4": "закрити після 4 діб без нового максимуму",
      "Z3p": "3 доби без нового максимуму і в плюсі — закрити", "D5": "закрити на 5-й добі", "D6": "закрити на 6-й добі", "D8": "закрити на 8-й добі", "D9": "закрити на 9-й добі"}
print("Варіанти ($ на угоду; t — парна різниця з «як зараз»):")
for c, nm in NM.items():
    dd_ = X[c] - X.V0; tt = dd_.mean() / (dd_.std() / np.sqrt(len(dd_))) if c != "V0" and dd_.std() > 0 else 0.0
    by = [X[X.y == y][c].mean() for y in ys]; b0 = [X[X.y == y].V0.mean() for y in ys]
    ok = c != "V0" and tt >= 2 and all(a > b for a, b in zip(by, b0))
    print(f"  {nm:48s} ${X[c].mean():+.2f} (t={tt:+.1f}) · по роках: " + " | ".join(f"{y}: {v:+.2f}" for y, v in zip(ys, by)) + ("   <<< ПРАЦЮЄ" if ok else ""))
