"""READ-ONLY. «ДЗЕРКАЛЬНИЙ РІВЕНЬ»: день закрився за рівнем → рівень стає опором (або підтримкою) → ціна повертається до нього → вхід від рівня (29.11.2026, питання власниці).
Записано ДО запуску. ГІПОТЕЗА (наша автоматизація; ідея «пробитий рівень міняє роль» — загальновідома, ЗОВНІШНЄ). Нічого не вмикає.
РІВНІ: сильні денні зони Офісу (office_day_levels.find_levels, перераховані на кожен день лише за минулим). 42 наші монети (A) + 30 інших (B), 2020–2026.
КРОК 1 — ЗЛАМ ЗА ДЕНЬ: день закрився НИЖЧЕ низу зони (попередній — ні) → зона тепер опір, шукаємо SHORT. Дзеркально: закрився ВИЩЕ верху → зона підтримка, шукаємо LONG.
КРОК 2 — ПОВЕРНЕННЯ (ретест), до 10 діб, годинні свічки: ціна торкнулась ближнього краю зони з нового боку. Якщо раніше дійшла до наступного рівня — «пішла без повернення».
КРОК 3 — ВХІД, два способи:
  ЛІМІТ   заявка на ближньому краї зони; стоп за дальнім краєм зони + 0,1 ATR(H1).
  ВІДБІЙ  після торкання чекаємо (до 12 год) годинну свічку, що закрилась назад за ближнім краєм у бік угоди; вхід на її закритті; стоп за екстремумом від торкання + 0,1 ATR.
           Якщо до того година закрилась за дальнім краєм зони — рівень не втримав, входу немає.
  Стоп від 0,3% до 6% ціни, інакше пропуск. Цілі: 2R і «наступний рівень» (якщо він далі 1R). Утримання до 10 діб. Стоп першим. $10, комісія 0,10%.
РОЗРІЗИ: скільки днів спирались на рівень (< 30 / 30+); коли повернулась (у перші 24 год / 2–3 доби / 4–10 діб); напрям; день зламу був сильним (розмах ≥ 1,5 середнього) чи ні.
«ПРАЦЮЄ» = плюс у всіх 6 клітинках (A, B × P1 2020–21, P2 2022–23, P3 2024–26; n ≥ 50).
Використання: mirror_lab.py CANDLES_DIR S42"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))
import numpy as np, pandas as pd
import office_day_levels as ol
D, S42 = sys.argv[1], set(sys.argv[2].split(","))
WAIT = 240; HOLD = 240; ST = []; TR = []
def sim(h, l, c, i, sd, e, sl, tp):
    risk = sd * (e - sl)
    for j in range(i + 1, min(len(c), i + 1 + HOLD)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0
        if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk
    return sd * (c[min(len(c) - 1, i + HOLD)] - e) / risk
for s in sorted(x for x in os.listdir(D) if os.path.exists(f"{D}/{x}/15m.csv")):
    if s in ("XAUUSDT", "XAGUSDT"): continue
    d = pd.read_csv(f"{D}/{s}/15m.csv", usecols=["open_time", "open", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time")
    gd = d.groupby(d.open_time // 86400 * 86400).agg(n=("close", "size"), h=("high", "max"), l=("low", "min"), c=("close", "last")).reset_index(); gd = gd[gd.n >= 90]
    days = [{"t": float(a), "h": float(b), "l": float(c_), "c": float(e)} for a, b, c_, e in zip(gd.open_time, gd.h, gd.l, gd.c)]
    if len(days) < 460: continue
    g = d.groupby(d.open_time // 3600 * 3600).agg(n=("close", "size"), o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last")).reset_index(); g = g[g.n == 4]
    t, o, h, l, c = (g[k].to_numpy(float) for k in ("open_time", "o", "h", "l", "c")); n = len(c); pc = np.r_[c[0], c[:-1]]
    A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    rng = np.array([x["h"] - x["l"] for x in days]); avg = pd.Series(rng).rolling(20).mean().shift(1).to_numpy(); grp = "A" if s in S42 else "B"
    for di in range(400, len(days) - 1):
        lv = [z for z in ol.find_levels(days[max(0, di - 800):di]) if z["touch"] >= 10 or z["w"] >= 3]
        if not lv: continue
        c0, c1 = days[di - 1]["c"], days[di]["c"]; i0 = int(np.searchsorted(t, days[di]["t"] + 86400))
        if i0 + WAIT + HOLD >= n or i0 < 20: continue
        y = pd.Timestamp(days[di]["t"], unit="s").year; P = "P1" if y <= 2021 else ("P2" if y <= 2023 else "P3"); strong = bool(avg[di] > 0 and rng[di] >= 1.5 * avg[di])
        for z in lv:
            sd = -1 if (c0 >= z["lo"] and c1 < z["lo"]) else (1 if (c0 <= z["hi"] and c1 > z["hi"]) else 0)      # sd — напрям УГОДИ (за зламом)
            if not sd: continue
            near, far = (z["lo"], z["hi"]) if sd < 0 else (z["hi"], z["lo"])                                     # near — край, до якого ціна повернеться; far — за ним рівень «не втримав»
            nx = [q for q in lv if q["hi"] < z["lo"]][-1:] if sd < 0 else [q for q in lv if q["lo"] > z["hi"]][:1]
            tgt = (nx[0]["hi"] if sd < 0 else nx[0]["lo"]) if nx else None; rt = None; first = "нічого"
            for j in range(i0, i0 + WAIT):
                if tgt is not None and ((l[j] <= tgt) if sd < 0 else (h[j] >= tgt)): first = "пішла без повернення"; break
                if (h[j] >= near) if sd < 0 else (l[j] <= near): first = "повернулась до рівня"; rt = j; break
            tb = "30+ днів" if z["touch"] >= 30 else "< 30 днів"; ST.append((grp, P, sd, first, tb, strong))
            if rt is None or not A[rt] > 0: continue
            when = "у перші 24 год" if rt - i0 < 24 else ("2–3 доби" if rt - i0 < 72 else "4–10 діб")
            for kind in ("ЛІМІТ", "ВІДБІЙ"):
                if kind == "ЛІМІТ":
                    i_e, e, sl = rt, near, far - sd * 0.1 * A[rt]
                    if (h[rt] >= sl) if sd < 0 else (l[rt] <= sl): TR.append((grp, P, sd, kind, tb, when, strong, -10.0 - 10 * 0.001 * e / abs(e - sl), np.nan)); continue   # той самий бар дійшов до стопа
                else:
                    i_e = None; ext = h[rt] if sd < 0 else l[rt]
                    for j in range(rt, rt + 12):
                        ext = max(ext, h[j]) if sd < 0 else min(ext, l[j])
                        if sd * (c[j] - far) < 0 and -sd * (c[j] - far) > 0 and ((c[j] > far) if sd < 0 else (c[j] < far)): break        # закрилась за дальнім краєм — не втримав
                        if ((c[j] < near and c[j] < o[j]) if sd < 0 else (c[j] > near and c[j] > o[j])): i_e = j; break
                    if i_e is None: continue
                    e = c[i_e]; sl = ext - sd * 0.1 * A[i_e]
                risk = sd * (e - sl)
                if risk <= 0 or not (0.003 <= risk / e <= 0.06): continue
                fee = 0.001 * e / risk; r2 = sim(h, l, c, i_e, sd, e, sl, e + sd * 2 * risk) - fee
                rn = (sim(h, l, c, i_e, sd, e, sl, tgt) - fee) if (tgt is not None and sd * (tgt - e) >= risk) else np.nan
                TR.append((grp, P, sd, kind, tb, when, strong, 10 * r2, 10 * rn))
    print(s, len(days), flush=True)
S_ = pd.DataFrame(ST, columns=["g", "P", "sd", "first", "рівень", "strong"]); T = pd.DataFrame(TR, columns=["g", "P", "sd", "kind", "рівень", "коли", "strong", "u2", "un"]); CELLS = [(g, p) for g in "AB" for p in ("P1", "P2", "P3")]
print(f"\nДЗЕРКАЛЬНИЙ РІВЕНЬ: денних зламів {len(S_)}; що сталося першим за 10 діб:")
for nm, x in (("усі", S_), ("рівень 30+ днів", S_[S_["рівень"] == "30+ днів"]), ("рівень < 30 днів", S_[S_["рівень"] == "< 30 днів"]), ("злам униз", S_[S_.sd < 0]), ("злам угору", S_[S_.sd > 0]), ("день зламу сильний", S_[S_.strong]), ("день зламу звичайний", S_[~S_.strong])):
    v = x["first"].value_counts(normalize=True); print(f"  {nm:22s} n={len(x):6d} | повернулась до рівня {100*v.get('повернулась до рівня',0):.0f}% · пішла без повернення {100*v.get('пішла без повернення',0):.0f}% · нічого {100*v.get('нічого',0):.0f}%")
def line(nm, x):
    if len(x) < 30: return False
    out = []; ok = True
    for col in ("u2", "un"):
        cs = []
        for g, p in CELLS:
            z = x[(x.g == g) & (x.P == p)][col].dropna(); cs.append(f"{z.mean():+.2f}" if len(z) >= 50 else "—"); ok = ok and (len(z) >= 50 and z.mean() > 0) if col == "u2" else ok
        out.append(f"{'2R' if col == 'u2' else 'рівень'} {x[col].mean():+.2f} [{' | '.join(cs[:3])} || {' | '.join(cs[3:])}]")
    print(f"  {nm:40s} n={len(x):6d} виграшних {100*(x.u2>0).mean():.0f}% | " + " · ".join(out) + ("   <<< ПЛЮС У ВСІХ 6 (2R)" if ok else "")); return ok
good = []
for kind in ("ЛІМІТ", "ВІДБІЙ"):
    X = T[T.kind == kind]; print(f"\n######## ВХІД «{kind}» від дзеркального рівня: угод {len(X)};  $ на угоду, клітинки A·P1 | A·P2 | A·P3 || B·P1 | B·P2 | B·P3")
    for nm, m in (("усі", X.sd != 0), ("SHORT (рівень став опором)", X.sd < 0), ("LONG (рівень став підтримкою)", X.sd > 0), ("рівень 30+ днів", X["рівень"] == "30+ днів"), ("рівень < 30 днів", X["рівень"] == "< 30 днів"),
                  ("повернулась у перші 24 год", X["коли"] == "у перші 24 год"), ("повернулась за 2–3 доби", X["коли"] == "2–3 доби"), ("повернулась за 4–10 діб", X["коли"] == "4–10 діб"), ("день зламу сильний", X.strong), ("день зламу звичайний", ~X.strong),
                  ("30+ днів і сильний день", (X["рівень"] == "30+ днів") & X.strong), ("30+ днів і SHORT", (X["рівень"] == "30+ днів") & (X.sd < 0)), ("30+ днів, сильний день, перші 24 год", (X["рівень"] == "30+ днів") & X.strong & (X["коли"] == "у перші 24 год"))):
        if line(nm, X[m]): good.append(f"{kind} · {nm}")
print("\nПЛЮС У ВСІХ 6 КЛІТИНКАХ: " + ("; ".join(good) if good else "НІЧОГО"))
