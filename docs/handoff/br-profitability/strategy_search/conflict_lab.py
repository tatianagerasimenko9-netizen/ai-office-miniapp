"""READ-ONLY. ОДНА МОНЕТА — РІЗНІ СИГНАЛИ: ІНТРАДЕЙ проти / разом із відкритим СВІНГ (01.12.2026, власниця: SOL — СВІНГ SHORT відкритий, ІНТРАДЕЙ LONG узяв ціль,
ІНТРАДЕЙ SHORT TOP вибило; «для чого записуються сигнали — визначити, як вони поводяться разом»). Записано ДО запуску. ГІПОТЕЗА.
Живі дані 11–30.11 (50 випадків): ІНТРАДЕЙ проти відкритого СВІНГ — 8 цілей / 25 стопів; в один бік — 2 цілі / 14 стопів (замало для висновку).
ДАНІ: ІНТРАДЕЙ — td_signals.py (12 монет, 2024–2026), результат на 15-хвилинках (стоп першим, до 48 год); СВІНГ — угоди signal_life_lab (ті самі 12 монет; одна позиція на монету;
  відкрита від ts до ts + end хв; вхід = закриття 15-хвилинки перед ts, Stop Loss з rp, Take Profit 6R). Ризик $10, комісія 0,10%.
A. ІНТРАДЕЙ за станом СВІНГ на тій самій монеті в момент сигналу: немає · в один бік · у протилежний. $ на сигнал по роках.
   «ПРАЦЮЄ» як позначка = група краща / гірша за «немає» в кожному році (n ≥ 50).
B. СВІНГ, у якому з'явився ПЕРШИЙ протилежний ІНТРАДЕЙ: тримати далі · закрити все за ціною сигналу · закрити половину. Те саме для ПЕРШОГО ІНТРАДЕЙ в один бік:
   тримати · докупити $10 ризику за ціною сигналу (той самий Stop Loss і Take Profit СВІНГ). «КРАЩЕ» = більше $ за «тримати» в кожному році (n ≥ 50).
D. (додано ДО запуску на реальних даних, після перевірки на випадковому блуканні, де «в кожному році» проходило випадково) — для всіх «КРАЩЕ/ГІРШЕ» ще й t ≥ 2:
   для A — різниця з «немає» (Welch), для B — парна різниця з «тримати» (для докупівлі — з випадковою докупівлею).
C. Контроль для B: та сама дія у випадковий момент тієї самої угоди СВІНГ (зерно 7).
E. ДОПОВНЕННЯ (01.12.2026, власниця: «пересидіти інтрадей — свінг потім іде до цілі? або закрити половину свінга, поторгувати інтрадей і довідкрити свінг — покрути»). Записано ДО запуску.
   Лише СВІНГ, у якому з'явився ПЕРШИЙ протилежний ІНТРАДЕЙ. Ціна дії — закриття 15-хвилинки перед сигналом ІНТРАДЕЙ; кінець ІНТРАДЕЙ — його ціль / стоп / 48 год.
   V0 тримати СВІНГ, ІНТРАДЕЙ не брати · V1 закрити СВІНГ · V2 закрити половину СВІНГ · V3 тримати СВІНГ і взяти ІНТРАДЕЙ ($10 ризику) ·
   V4 закрити половину СВІНГ, взяти ІНТРАДЕЙ; після кінця ІНТРАДЕЙ довідкрити половину СВІНГ за ціною на той момент (ті самі SL і TP СВІНГ, ризик $5), якщо ціна ще між SL і TP ·
   V5 закрити весь СВІНГ, взяти ІНТРАДЕЙ; після кінця ІНТРАДЕЙ відкрити СВІНГ знову (ризик $10) за тих самих умов.
   Окремо: як часто СВІНГ після протилежного ІНТРАДЕЙ доходить до своєї цілі / стопа; як часто сам протилежний ІНТРАДЕЙ дійшов до цілі.
   $ — сума всіх частин на один випадок; комісія 0,10% за кожен вхід. «КРАЩЕ» = більше за V0 у кожному році (n ≥ 50) і t ≥ 2 (парна різниця).
Використання: conflict_lab.py CANDLES_DIR TD_SIG.csv ROWS_DIR"""
import os, sys
import numpy as np, pandas as pd
CD, SIG, RD = sys.argv[1], sys.argv[2], sys.argv[3]; FEE = 0.001; W48 = 192
TD = pd.read_csv(SIG); SW = pd.concat([pd.read_csv(f"{RD}/{f}") for f in sorted(os.listdir(RD)) if ".csv" in f], ignore_index=True)
SW = SW[(SW.strat == "СВІНГ") & SW.sym.isin(TD.sym.unique())].drop_duplicates(["sym", "ts", "side"]); RNG = np.random.default_rng(7)


def run(H, L, C, i0, i1, sd, e, sl, tp, risk=None):
    risk = sd * (e - sl) if risk is None else risk
    for j in range(i0, min(i1, len(C))):
        if (L[j] <= sl) if sd > 0 else (H[j] >= sl): return sd * (sl - e) / risk
        if (H[j] >= tp) if sd > 0 else (L[j] <= tp): return sd * (tp - e) / risk
    j = min(i1, len(C)) - 1; return sd * (C[j] - e) / risk


def run2(H, L, C, i0, i1, sd, e, sl, tp, risk=None):
    """→ (R, індекс кінця, як закінчилась: 'tp' / 'sl' / 'time')."""
    risk = sd * (e - sl) if risk is None else risk
    for j in range(i0, min(i1, len(C))):
        if (L[j] <= sl) if sd > 0 else (H[j] >= sl): return sd * (sl - e) / risk, j, "sl"
        if (H[j] >= tp) if sd > 0 else (L[j] <= tp): return sd * (tp - e) / risk, j, "tp"
    j = min(i1, len(C)) - 1; return sd * (C[j] - e) / risk, j, "time"


A_ = []; B_ = []; E_ = []
TDQ = {s_: g_.sort_values("ts").reset_index(drop=True) for s_, g_ in TD.groupby("sym")}
for sym, G in TD.groupby("sym"):
    try: d = pd.read_csv(f"{CD}/{sym}/15m.csv", usecols=["open_time", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float); H, L, C = (d[k].to_numpy(float) for k in ("high", "low", "close"))
    W = SW[SW.sym == sym].sort_values("ts"); ws = W.ts.to_numpy(float); we = (W.ts + 60 * W.end).to_numpy(float); wsd = W.side.to_numpy(int)
    tds = G.sort_values("ts"); tts = tds.ts.to_numpy(float); tsd = tds.side.to_numpy(int)
    # A
    for q in tds.itertuples(index=False):
        i0 = int(np.searchsorted(t, q.ts))
        if i0 >= len(t) - W48 or abs(t[i0] - q.ts) > 900: continue
        sd = int(q.side); risk = sd * (q.e - q.sl)
        if risk <= 0: continue
        r = run(H, L, C, i0, i0 + W48, sd, q.e, q.sl, q.tp); k = np.nonzero((ws <= q.ts) & (we > q.ts))[0]
        st = "немає" if not len(k) else ("в один бік" if wsd[k[-1]] == sd else "проти")
        A_.append((pd.Timestamp(q.ts, unit="s").year, st, 10 * (r - FEE * q.e / risk)))
    # B
    for w in W.itertuples(index=False):
        i0 = int(np.searchsorted(t, w.ts)); i1 = int(np.searchsorted(t, w.ts + 60 * 14400))
        if i0 < 1 or i1 >= len(t) or abs(t[i0] - w.ts) > 900: continue
        sd = int(w.side); e = C[i0 - 1]; risk = e * w.rp; sl = e - sd * risk; tp = e + sd * 6 * risk; endt = w.ts + 60 * w.end
        for kind, cond in (("протилежний", tsd != sd), ("в один бік", tsd == sd)):
            k = np.nonzero((tts > w.ts) & (tts < endt) & cond)[0]
            if not len(k): continue
            j = int(np.searchsorted(t, tts[k[0]]))
            if j <= i0 or j >= i1: continue
            jr = int(RNG.integers(i0 + 1, max(i0 + 2, int(np.searchsorted(t, endt)))))     # контроль: випадковий момент тієї ж угоди
            out = {}
            for tag, jj in (("", j), ("_r", jr)):
                p = C[jj - 1]; hold = run(H, L, C, jj, i1, sd, e, sl, tp, risk); close = sd * (p - e) / risk
                add = run(H, L, C, jj, i1, sd, p, sl, tp) if sd * (p - sl) > 0 and sd * (tp - p) > 0 else np.nan
                fee2 = FEE * p / (sd * (p - sl)) if sd * (p - sl) > 0 else np.nan
                out["hold" + tag] = 10 * hold; out["close" + tag] = 10 * close; out["half" + tag] = 5 * (hold + close); out["add" + tag] = 10 * (add - fee2) if add == add else np.nan
            B_.append(dict(y=pd.Timestamp(w.ts, unit="s").year, kind=kind, **out))
            if kind == "протилежний":
                q = TDQ[sym][TDQ[sym].ts == tts[k[0]]].iloc[0]
                tsd_ = int(q.side); trisk = tsd_ * (q.e - q.sl)
                if trisk <= 0: continue
                rt, je, how_t = run2(H, L, C, j, j + W48, tsd_, q.e, q.sl, q.tp); ut = 10 * (rt - FEE * q.e / trisk)
                p = C[j - 1]; feeS = FEE * e / risk
                Rh, _, how_s = run2(H, L, C, j, i1, sd, e, sl, tp, risk)
                hold = 10 * Rh; close = 10 * sd * (p - e) / risk
                p2 = C[je]; ok2 = sd * (p2 - sl) > 0 and sd * (tp - p2) > 0 and je + 1 < i1
                re = 10 * (run2(H, L, C, je + 1, i1, sd, p2, sl, tp)[0] - FEE * p2 / (sd * (p2 - sl))) if ok2 else 0.0   # нова угода СВІНГ, ризик $10 від p2
                E_.append(dict(y=pd.Timestamp(w.ts, unit="s").year, how_s=how_s, how_t=how_t,
                               V0=hold, V1=close, V2=0.5 * (hold + close), V3=hold + ut, V4=0.5 * close + ut + 0.5 * re, V5=close + ut + re))
A = pd.DataFrame(A_, columns=["y", "st", "u"]); B = pd.DataFrame(B_); ys = sorted(A.y.unique())
print(f"A. ІНТРАДЕЙ ({len(A)} сигналів) за станом СВІНГ на тій самій монеті. $ на сигнал при ризику $10, комісія 0,10%.")
base = {y: A[(A.y == y) & (A.st == "немає")].u.mean() for y in ys}
for st in ("немає", "в один бік", "проти"):
    z = A[A.st == st]; by = [(y, z[z.y == y].u) for y in ys]
    tag = ""; nb = A[A.st == "немає"].u
    tw = (z.u.mean() - nb.mean()) / np.sqrt(z.u.var() / max(len(z), 1) + nb.var() / max(len(nb), 1)) if len(z) > 2 else 0.0
    if st != "немає" and abs(tw) >= 2 and all(len(v) >= 50 for _, v in by):
        if all(v.mean() > base[y] for y, v in by): tag = "   <<< КРАЩЕ за «немає» в кожному році"
        if all(v.mean() < base[y] for y, v in by): tag = "   <<< ГІРШЕ за «немає» в кожному році"
    print(f"  СВІНГ {st:12s} n={len(z):5d} ({100*len(z)/len(A):2.0f}%) · ${z.u.mean():+.2f} · стоп {100*(z.u < -9).mean():.0f}% · t={tw:+.1f} · по роках: " + " | ".join(f"{y}: {v.mean():+.2f} ({len(v)})" for y, v in by) + tag)
print("\nB. ВІДКРИТИЙ СВІНГ, коли з'являється перший ІНТРАДЕЙ на тій самій монеті. $ на угоду СВІНГ з цього моменту (у дужках — та сама дія у випадковий момент).")
yb = sorted(B.y.unique()) if len(B) else []
for kind, acts in (("протилежний", ("hold", "close", "half")), ("в один бік", ("hold", "add"))):
    z = B[B.kind == kind]; yy = [y for y in yb if (z.y == y).sum() >= 50]
    print(f"-- ІНТРАДЕЙ {kind}: угод СВІНГ {len(z)}")
    NM = {"hold": "тримати", "close": "закрити все", "half": "закрити половину", "add": "докупити $10 ризику (лише сама докупівля)"}
    for a in acts:
        v = z[a]; vr = z[a + "_r"]
        by = [z[z.y == y][a].mean() for y in yy]; bh = [z[z.y == y]["hold"].mean() for y in yy]; br = [z[z.y == y][a + "_r"].mean() for y in yy]
        tag = ""; dd = (z[a] - (z["add_r"] if a == "add" else z["hold"])).dropna(); tp_ = dd.mean() / (dd.std() / np.sqrt(len(dd))) if len(dd) > 2 and dd.std() > 0 else 0.0
        if a in ("close", "half") and yy and tp_ >= 2 and all(x > h for x, h in zip(by, bh)): tag = "   <<< КРАЩЕ за «тримати» в кожному році"
        if a == "add" and yy and tp_ >= 2 and all(x > 0 and x > r for x, r in zip(by, br)): tag = "   <<< ДОКУПІВЛЯ В ПЛЮСІ І КРАЩА ЗА ВИПАДКОВУ в кожному році"
        print(f"  {NM[a]:42s} ${v.mean():+.2f} (випадково {vr.mean():+.2f}) · t={tp_:+.1f} · по роках: " + " | ".join(f"{y}: {x:+.2f} ({r:+.2f})" for y, x, r in zip(yy, by, br)) + tag)


E = pd.DataFrame(E_)
if len(E):
    ye = [y for y in sorted(E.y.unique()) if (E.y == y).sum() >= 50]
    print(f"\nE. СВІНГ + перший протилежний ІНТРАДЕЙ: {len(E)} випадків. $ на випадок (усі частини разом), ризик $10, комісія 0,10%.")
    print(f"  Як закінчився СВІНГ, якщо його тримати: ціль {100*(E.how_s == 'tp').mean():.0f}% · стоп {100*(E.how_s == 'sl').mean():.0f}% · за часом {100*(E.how_s == 'time').mean():.0f}%")
    print(f"  Як закінчився протилежний ІНТРАДЕЙ: ціль {100*(E.how_t == 'tp').mean():.0f}% · стоп {100*(E.how_t == 'sl').mean():.0f}% · за часом {100*(E.how_t == 'time').mean():.0f}%")
    NM = {"V0": "тримати СВІНГ, ІНТРАДЕЙ не брати", "V1": "закрити СВІНГ", "V2": "закрити половину СВІНГ", "V3": "тримати СВІНГ + взяти ІНТРАДЕЙ",
          "V4": "половину СВІНГ закрити + ІНТРАДЕЙ + довідкрити половину", "V5": "закрити СВІНГ + ІНТРАДЕЙ + відкрити СВІНГ знову"}
    for c, nm in NM.items():
        dd = E[c] - E.V0; tt = dd.mean() / (dd.std() / np.sqrt(len(dd))) if c != "V0" and dd.std() > 0 else 0.0
        by = [E[E.y == y][c].mean() for y in ye]; b0 = [E[E.y == y].V0.mean() for y in ye]
        tag = "   <<< КРАЩЕ за «тримати» в кожному році" if c != "V0" and tt >= 2 and ye and all(a > b for a, b in zip(by, b0)) else ""
        print(f"  {nm:58s} ${E[c].mean():+.2f} (t={tt:+.1f}) · по роках: " + " | ".join(f"{y}: {v:+.2f}" for y, v in zip(ye, by)) + tag)
