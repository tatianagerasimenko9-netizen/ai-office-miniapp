"""READ-ONLY. «СТИКОВКА БАРІВ НА РІВНІ ДО КОПІЙКИ» (модель рівня за барами, про яку каже власниця: «Герчик дивиться бари, ціна сходиться майже до копійок») — перевірка на історії крипти (29.11.2026).
ДЖЕРЕЛО: у матеріалах власниці (docs/strategies/GERCHIK_LEVELS_UA.md) цієї моделі з правилами НЕМАЄ → опис нижче = ЗОВНІШНЄ (загальновідома схема «бар, що сформував рівень → бар, що підтвердив
точка в точку → другий бар із невеликим люфтом → лімітна заявка від рівня з коротким стопом, ціль від 3 до 1»); усі числа = ГІПОТЕЗА, записані ДО запуску. Нічого не вмикає.
Графіки: 1 год, 4 год, день. 42 наші монети (A) + 30 інших (B), 2020–2026. Для опору (SHORT); для підтримки дзеркально (LONG).
  РІВЕНЬ    максимум бару-розвороту (вищий за 2 бари з кожного боку) за останні 60 барів, не пробитий відтоді.
  БАР 1     попередній бар торкнувся рівня ТОЧНО: його максимум відрізняється від рівня не більше ніж на «точність» (0,02% / 0,05% / 0,10% ціни) і він закрився нижче рівня.
  БАР 2     поточний бар: максимум не вище рівня (+ точність) і не далі 0,3 ATR від нього («люфт»), закрився нижче рівня.
  ВХІД      лімітна заявка на (рівень − 0,2 × стоп), діє 3 наступні бари; якщо раніше бар закрився вище рівня — скасовано.
  СТОП      (рівень + 0,8 × стоп), де «стоп» = 0,3 / 0,6 / 1,0 ATR цього графіка (короткий, як у схемі). ЦІЛЬ 3R і 4R. Утримання до 40 барів. Стоп першим.
  Комісія: показано обидві — 0,10% (ринкова) і 0,04% (лімітна) за круг. Ризик $10.
Контроль: те саме БЕЗ вимоги точності (бар 1 просто біля рівня, до 0,3 ATR) — щоб побачити, чи додає щось саме «до копійки».
«ПРАЦЮЄ» = плюс у всіх 6 клітинках (A, B × P1 2020–21, P2 2022–23, P3 2024–26; n ≥ 50) при комісії 0,04%.
Використання: bars_lab.py CANDLES_DIR S42"""
import os, sys
import numpy as np, pandas as pd
D, S42 = sys.argv[1], set(sys.argv[2].split(","))
TFS = ((3600, "1 год"), (14400, "4 год"), (86400, "день")); TOLS = (0.0002, 0.0005, 0.0010, None); STOPS = (0.3, 0.6, 1.0); LB = 60; HOLD = 40; R = []
for s in sorted(x for x in os.listdir(D) if os.path.exists(f"{D}/{x}/15m.csv")):
    if s in ("XAUUSDT", "XAGUSDT"): continue
    d = pd.read_csv(f"{D}/{s}/15m.csv", usecols=["open_time", "open", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time"); grp = "A" if s in S42 else "B"
    for per, tfn in TFS:
        g = d.groupby(d.open_time // per * per).agg(n=("close", "size"), h=("high", "max"), l=("low", "min"), c=("close", "last")).reset_index(); g = g[g.n >= per // 900 * 0.9]
        t, hh, ll, cc = (g[k].to_numpy(float) for k in ("open_time", "h", "l", "c")); n = len(cc)
        if n < 300: continue
        pc = np.r_[cc[0], cc[:-1]]; A = pd.Series(np.maximum(hh - ll, np.maximum(abs(hh - pc), abs(ll - pc)))).rolling(14).mean().to_numpy()
        for side in (-1, 1):                                                        # −1: опір → SHORT; +1: підтримка → LONG (дзеркалимо ціни)
            H, L, C = (hh, ll, cc) if side < 0 else (-ll, -hh, -cc)
            piv = np.zeros(n, bool); piv[2:-2] = (H[2:-2] > H[:-4]) & (H[2:-2] > H[1:-3]) & (H[2:-2] >= H[3:-1]) & (H[2:-2] >= H[4:])
            for i in range(LB + 5, n - HOLD - 4):
                a = A[i]
                if not a > 0: continue
                px = abs(C[i]); lo = i - LB; w = H[lo:i - 2]; pv = piv[lo:i - 2]
                if not pv.any(): continue
                cand = np.flatnonzero(pv & (np.abs(w - H[i - 1]) <= 0.3 * a))        # рівні, біля яких був бар 1
                if not len(cand): continue
                done = set()
                for k in cand[::-1]:
                    Lv = w[k]; p = lo + k
                    if H[p + 1:i - 1].max(initial=-1e99) > Lv + 0.001 * px: continue   # рівень уже пробивали
                    if not (C[i - 1] < Lv and C[i] < Lv and H[i] <= Lv + 0.001 * px and H[i] >= Lv - 0.3 * a): continue
                    dev = abs(H[i - 1] - Lv) / px
                    for tol in TOLS:
                        if tol is not None and (dev > tol or H[i] > Lv + tol * px): continue
                        if tol in done: continue
                        done.add(tol)
                        for sm in STOPS:
                            st = sm * a; e = Lv - 0.2 * st; sl = Lv + 0.8 * st; f = None
                            for j in range(i + 1, i + 4):
                                if H[j] >= e: f = j; break
                                if C[j] > Lv: break
                            if f is None or st / px < 0.0008: continue
                            res = {}
                            for kR in (3, 4):
                                tp = e - kR * st; r = None
                                if H[f] >= sl: r = -1.0
                                else:
                                    for j in range(f + 1, f + 1 + HOLD):
                                        if H[j] >= sl: r = -1.0; break
                                        if L[j] <= tp: r = float(kR); break
                                    if r is None: r = (e - C[f + HOLD]) / st
                                res[kR] = r
                            y = pd.Timestamp(t[i], unit="s").year
                            R.append((tfn, grp, "P1" if y <= 2021 else ("P2" if y <= 2023 else "P3"), side, "без вимоги" if tol is None else f"{tol*100:.2f}%", sm, 100 * st / px, res[3], res[4]))
                    break                                                           # один рівень на бар (найсвіжіший)
    print(s, flush=True)
W = pd.DataFrame(R, columns=["tf", "g", "P", "side", "tol", "sm", "sp", "r3", "r4"]); CELLS = [(g, p) for g in "AB" for p in ("P1", "P2", "P3")]; good = []
print(f"\nСТИКОВКА БАРІВ НА РІВНІ: записів {len(W)}. Формат: $ на угоду при комісії 0,04% [клітинки A·P1 | A·P2 | A·P3 || B·P1 | B·P2 | B·P3]; у дужках — при 0,10%")
for tf in ("1 год", "4 год", "день"):
    for tol in ("0.02%", "0.05%", "0.10%", "без вимоги"):
        for sm in STOPS:
            x = W[(W.tf == tf) & (W.tol == tol) & (W.sm == sm)]
            if len(x) < 60: continue
            for col in ("r3", "r4"):
                u = 10 * (x[col] - 0.0004 / (x.sp / 100)); u10 = 10 * (x[col] - 0.0010 / (x.sp / 100)); cs = []; ok = True
                for g, p in CELLS:
                    z = u[(x.g == g) & (x.P == p)]; cs.append(f"{z.mean():+.2f}" if len(z) >= 50 else "—"); ok = ok and len(z) >= 50 and z.mean() > 0
                if ok: good.append(f"{tf} · точність {tol} · стоп {sm} ATR · ціль {col[1]}R")
                print(f"  {tf:5s} точність {tol:10s} стоп {sm} ATR ({x.sp.median():.2f}% ціни) ціль {col[1]}R: n={len(x):6d} виграшних {100*(x[col]>0).mean():.0f}% | {u.mean():+.2f} [{' | '.join(cs[:3])} || {' | '.join(cs[3:])}] ({u10.mean():+.2f}) | LONG {u[x.side>0].mean():+.2f}, SHORT {u[x.side<0].mean():+.2f}" + ("   <<< ПЛЮС У ВСІХ 6" if ok else ""))
print("\nПЛЮС У ВСІХ 6 КЛІТИНКАХ: " + ("; ".join(good) if good else "НІЧОГО"))
