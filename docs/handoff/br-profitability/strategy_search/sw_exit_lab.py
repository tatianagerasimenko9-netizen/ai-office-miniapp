"""READ-ONLY. СВІНГ: ЧИ ВІДДАЄМО ПРИБУТОК, КОЛИ ЗАКРИВАЄМО ЗА ЧАСОМ (01.12.2026, питання власниці: «лише 3% доходить до цілі; за часом ми втрачаємо половину того, що пройшло —
був глибший прибуток, а потім відкотило»). Записано ДО запуску. ГІПОТЕЗА.
Раніше (журнал M, O, Q, BZ, CN): беззбиток, трейлінг 1R/0,5R, часткове закриття, ранній вихід — гірші за утримання. Тут — ІНШІ правила «захисту вже заробленого» і строк утримання.
УГОДИ: СВІНГ, 42 монети, 2021–2026 (sw_tp_prep.py: вхід, Stop Loss 3 ATR, Take Profit 6R), годинні свічки; стоп першим у спірній годині; ризик $10, комісія 0,10%.
СТАТИСТИКА: як закінчуються угоди (ціль / стоп / за часом); для закритих за часом — найбільший плюс за угоду (MFE) проти результату на закритті;
  частка угод, що були ≥ +2R, а закрились нижче +1R.
ВАРІАНТИ:
  V0 як зараз (до цілі, стопа або 10 діб).
  G1 «віддали половину»: коли найбільший плюс досяг ≥ +2R — закрити, якщо ціна віддала 50% цього плюсу (від входу).
  G2 те саме, але від ≥ +3R.   G3 те саме від ≥ +2R, але віддали 33%.
  G4 «замок»: коли плюс досяг ≥ +2R — Stop Loss на +1R (далі не рухається).   G5 «замок»: ≥ +3R → Stop Loss на +1,5R.
  H7 / H14 — тримати 7 / 14 діб замість 10.
  H10x «продовжити переможців»: на 10-й добі, якщо угода в плюсі ≥ +1R — тримати до 20 діб зі Stop Loss на +0,5R; інакше закрити.
«ПРАЦЮЄ» = краще за V0 у кожному році (n ≥ 100) і t ≥ 2 (парна різниця).
Використання: sw_exit_lab.py CANDLES_1H_DIR SW_SIG.csv"""
import os, sys
import numpy as np, pandas as pd
CD, SIG = sys.argv[1], sys.argv[2]; FEE = 0.001; H10 = 240
S = pd.read_csv(SIG); rows = []


def sim(H, L, C, i0, n, e, sl, tp, rule=None):
    """LONG-координати. rule: ('give', поріг R, частка) | ('lock', поріг R, рівень R) | ('ext',). → (R, вихід: tp/sl/time/rule)."""
    risk = e - sl; s_ = sl; peak = 0.0; i1 = min(len(C), i0 + n)
    for j in range(i0, i1):
        if L[j] <= s_: return (s_ - e) / risk, ("sl" if s_ == sl else "rule")
        if H[j] >= tp: return (tp - e) / risk, "tp"
        peak = max(peak, (H[j] - e) / risk)
        if rule and rule[0] == "give" and peak >= rule[1] and (C[j] - e) / risk <= peak * (1 - rule[2]): return (C[j] - e) / risk, "rule"
        if rule and rule[0] == "lock" and peak >= rule[1]: s_ = max(s_, e + rule[2] * risk)
    j = i1 - 1
    if rule and rule[0] == "ext" and j + 1 < len(C) and (C[j] - e) / risk >= 1.0:
        s2 = e + 0.5 * risk
        for k in range(j + 1, min(len(C), j + 1 + H10)):
            if L[k] <= s2: return 0.5, "rule"
            if H[k] >= tp: return (tp - e) / risk, "tp"
        k = min(len(C), j + 1 + H10) - 1; return (C[k] - e) / risk, "time"
    return (C[j] - e) / risk, "time"


for sym, G in S.groupby("sym"):
    try: d = pd.read_csv(f"{CD}/{sym}/1h.csv").drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float); h0, l0, c0 = (d[k].to_numpy(float) for k in ("high", "low", "close"))
    for q in G.itertuples(index=False):
        i0 = int(np.searchsorted(t, q.ts))
        if i0 < 1 or i0 + 2 * H10 + 2 >= len(t) or abs(t[i0] - q.ts) > 60: continue
        sd = int(q.side); H, L, C = (h0, l0, c0) if sd > 0 else (-l0, -h0, -c0); e, sl, tp = q.e * sd, q.sl * sd, q.tp * sd; risk = e - sl
        if risk <= 0: continue
        fee = FEE * q.e / risk; out = {}
        r0, how = sim(H, L, C, i0, H10, e, sl, tp)
        i1 = i0 + H10; seg_h = H[i0:i1]; seg_l = L[i0:i1]
        hit_s = np.nonzero(seg_l <= sl)[0]; hit_t = np.nonzero(seg_h >= tp)[0]; endi = min([x for x in (hit_s[0] if len(hit_s) else None, hit_t[0] if len(hit_t) else None) if x is not None] or [H10 - 1])
        mfe = (seg_h[:endi + 1].max() - e) / risk
        out["V0"] = 10 * (r0 - fee)
        for nm, rule, n in (("G1", ("give", 2.0, 0.5), H10), ("G2", ("give", 3.0, 0.5), H10), ("G3", ("give", 2.0, 0.33), H10), ("G4", ("lock", 2.0, 1.0), H10),
                            ("G5", ("lock", 3.0, 1.5), H10), ("H7", None, 168), ("H14", None, 336), ("H10x", ("ext",), H10)):
            out[nm] = 10 * (sim(H, L, C, i0, n, e, sl, tp, rule)[0] - fee)
        rows.append(dict(y=pd.Timestamp(q.ts, unit="s").year, how=how, mfe=mfe, r0=r0, **out))
X = pd.DataFrame(rows); ys = [y for y in sorted(X.y.unique()) if (X.y == y).sum() >= 100]
print(f"СВІНГ: {len(X)} угод, 2021–2026. Ризик $10, комісія 0,10%.")
for k, nm in (("tp", "до цілі"), ("sl", "Stop Loss"), ("time", "за часом (10 діб)")):
    z = X[X.how == k]; print(f"  {nm:18s} {100*len(z)/len(X):3.0f}% · ${z.V0.mean():+.2f} на угоду")
T = X[X.how == "time"]
print(f"Закриті за часом ({len(T)}): найбільший плюс за угоду в середньому +${10*T.mfe.mean():.0f} (медіана +${10*T.mfe.median():.0f}), закрились у середньому ${T.V0.mean():+.2f}.")
print(f"  були ≥ +2R ($20), а закрились нижче +1R ($10): {100*((T.mfe >= 2) & (T.r0 < 1)).mean():.0f}% · були ≥ +3R, а закрились нижче +1R: {100*((T.mfe >= 3) & (T.r0 < 1)).mean():.0f}%")
print(f"Усі угоди: були ≥ +2R, а закрились нижче +1R (стоп або час): {100*((X.mfe >= 2) & (X.r0 < 1)).mean():.0f}%")
NM = {"V0": "як зараз", "G1": "≥ +2R і віддали 50% — закрити", "G2": "≥ +3R і віддали 50% — закрити", "G3": "≥ +2R і віддали 33% — закрити",
      "G4": "≥ +2R → Stop Loss на +1R", "G5": "≥ +3R → Stop Loss на +1,5R", "H7": "тримати 7 діб", "H14": "тримати 14 діб", "H10x": "10 діб; у плюсі ≥ +1R — ще 10 діб зі стопом +0,5R"}
print("Варіанти ($ на угоду; t — парна різниця з «як зараз»):")
found = []
for c, nm in NM.items():
    dd = X[c] - X.V0; tt = dd.mean() / (dd.std() / np.sqrt(len(dd))) if c != "V0" and dd.std() > 0 else 0.0
    by = [X[X.y == y][c].mean() for y in ys]; b0 = [X[X.y == y].V0.mean() for y in ys]
    ok = c != "V0" and tt >= 2 and all(a > b for a, b in zip(by, b0)); found += [nm] if ok else []
    print(f"  {nm:52s} ${X[c].mean():+.2f} (t={tt:+.1f}) · по роках: " + " | ".join(f"{y}: {v:+.2f}" for y, v in zip(ys, by)) + ("   <<< ПРАЦЮЄ" if ok else ""))
print("ПРАЦЮЄ: " + ("; ".join(found) if found else "НІЧОГО"))
