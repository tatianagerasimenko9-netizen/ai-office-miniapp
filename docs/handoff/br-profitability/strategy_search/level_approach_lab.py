"""READ-ONLY. ЯК ЦІНА ПІДХОДИЛА ДО РІВНЯ НА МЕНШИХ ГРАФІКАХ ПЕРЕД ПРОБОЄМ — і чи має це значення (29.11.2026, питання власниці: «пиляли рівень, або стояла і не відкочувала»).
Записано ДО запуску. ГІПОТЕЗА (наша автоматизація). Нічого не вмикає.
ПОДІЯ та РЕЗУЛЬТАТ — як у level_cross_lab.py (година закрилась за сильною денною зоною; «дійшла» = торкнулась наступного рівня раніше, ніж година закрилась назад за зоною; до 7 діб).
Беремо лише СТАРІ рівні (спирались ≥ 30 днів) — ті, що показує апка. 42 наші монети (A) + 30 інших (B), 2020–2026.
ОЗНАКИ ПІДХОДУ на 15-хвилинках за 24 години ДО години пробою (ATR — годинний):
  ПИЛЯЛИ      скільки разів 15-хвилинка закривалась то по один, то по інший бік ближнього краю зони: 0 · 1–2 · 3+ («пиляли»)
  СТОЯЛА      частка 15-хвилинок за останні 6 год, що закрились не далі 1 ATR від краю зони з боку підходу: < 30% «здалеку» · 30–70% · > 70% «стояла під рівнем»
  ВІДКАТ      найбільший відхід від краю зони за останні 6 год: < 1,5 ATR «не відкочувала» · 1,5–3 ATR · > 3 ATR «відкочувала глибоко»
  ПРОКОЛ      чи була за 24 год годинна свічка, що заходила за ДАЛЬНІЙ край зони хвостом, але закрилась назад: так / ні
  СХОДИНКИ    за останні 6 год мінімуми (для пробою вгору) щодві години вищі за попередні (3 відрізки) — «підтискали сходинками»: так / ні
  ШВИДКІСТЬ   рух за 6 год у бік пробою: ≥ 4 ATR «ривком» / інакше «спокійно» (для поєднань)
«МАЄ ЗНАЧЕННЯ» = частка «дійшла» в корзині відрізняється від протилежної корзини в один бік в усіх 6 клітинках (A, B × P1 2020–21, P2 2022–23, P3 2024–26; n ≥ 50) і різниця ≥ 5 п.п. загалом.
Використання: level_approach_lab.py CANDLES_DIR S42"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))
import numpy as np, pandas as pd
import office_day_levels as ol
D, S42 = sys.argv[1], set(sys.argv[2].split(","))
T12 = set("BTCUSDT,ETHUSDT,SOLUSDT,XRPUSDT,DOGEUSDT,ADAUSDT,AVAXUSDT,LINKUSDT,BNBUSDT,LTCUSDT,DOTUSDT,ATOMUSDT".split(","))
HOLD = 168; rows = []
for s in sorted(x for x in os.listdir(D) if os.path.exists(f"{D}/{x}/15m.csv")):
    if s in ("XAUUSDT", "XAGUSDT"): continue
    d = pd.read_csv(f"{D}/{s}/15m.csv", usecols=["open_time", "open", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time")
    gd = d.groupby(d.open_time // 86400 * 86400).agg(n=("close", "size"), h=("high", "max"), l=("low", "min"), c=("close", "last")).reset_index(); gd = gd[gd.n >= 90]
    days = [{"t": float(a), "h": float(b), "l": float(c_), "c": float(e)} for a, b, c_, e in zip(gd.open_time, gd.h, gd.l, gd.c)]
    if len(days) < 460: continue
    g = d.groupby(d.open_time // 3600 * 3600).agg(n=("close", "size"), h=("high", "max"), l=("low", "min"), c=("close", "last")).reset_index(); g = g[g.n == 4]
    t, h, l, c = (g[k].to_numpy(float) for k in ("open_time", "h", "l", "c")); n = len(c); pc = np.r_[c[0], c[:-1]]
    t15 = d.open_time.to_numpy(float); c15 = d.close.to_numpy(float); h15 = d.high.to_numpy(float); l15 = d.low.to_numpy(float)
    A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    dc = np.array([x["c"] for x in days]); ma200 = pd.Series(dc).rolling(200).mean().to_numpy()
    grp = "A" if s in S42 else "B"; g2 = "BTC/ETH" if s in ("BTCUSDT", "ETHUSDT") else ("топ-12" if s in T12 else ("решта наших" if s in S42 else "30 інших"))
    for di in range(400, len(days)):
        day0 = days[di]["t"]; a = int(np.searchsorted(t, day0)); b = int(np.searchsorted(t, day0 + 86400))
        if b - a < 20 or a < 20: continue
        lv = [z for z in ol.find_levels(days[max(0, di - 800):di]) if z["touch"] >= 10 or z["w"] >= 3]   # цілі — усі сильні; події — лише зони 30+ днів
        if not lv: continue
        up200 = int(c[a - 1] > ma200[di - 1]) if ma200[di - 1] == ma200[di - 1] else -1; done = set()
        for i in range(a, b):
            if not A[i] > 0 or i + HOLD >= n or i < 8: continue
            for zi, z in enumerate(lv):
                sd = -1 if (pc[i] >= z["lo"] and c[i] < z["lo"]) else (1 if (pc[i] <= z["hi"] and c[i] > z["hi"]) else 0)
                if not sd or (zi, sd) in done or z["touch"] < 30: continue
                done.add((zi, sd)); nx = [q for q in lv if q["hi"] < z["lo"]][-1:] if sd < 0 else [q for q in lv if q["lo"] > z["hi"]][:1]
                if not nx: continue
                tgt = nx[0]["hi"] if sd < 0 else nx[0]["lo"]; e = c[i]; dist = sd * (tgt - e) / e
                if dist < 0.005: continue
                back = z["hi"] if sd < 0 else z["lo"]; risk = sd * (e - back)                    # дальній край зони: закриття години за ним = «повернулась»
                if risk <= 0: continue
                out = "нічого"; px = c[i + HOLD]; bars = HOLD
                for j in range(i + 1, i + 1 + HOLD):
                    if (h[j] >= tgt) if sd > 0 else (l[j] <= tgt): out = "дійшла"; px = tgt; bars = j - i; break
                    if sd * (c[j] - back) < 0: out = "повернулась"; px = c[j]; bars = j - i; break
                usd = 10 * (sd * (px - e) / risk - 0.001 * e / risk) if risk / e >= 0.0015 else np.nan
                sp = sd * (c[i] - c[i - 6]) / A[i]; y = pd.Timestamp(t[i], unit="s").year
                near = z["lo"] if sd < 0 else z["hi"]                                         # край зони, який пробили (ціна підходила до нього з боку зони)
                q1 = int(np.searchsorted(t15, t[i])); q0 = max(0, q1 - 96); q6 = max(0, q1 - 24); a_ = A[i]
                if q1 - q0 < 60: continue
                side15 = np.sign(sd * (c15[q0:q1] - near)); side15 = side15[side15 != 0]; saw = int((side15[1:] != side15[:-1]).sum()) if len(side15) > 1 else 0
                dist6 = sd * (near - c15[q6:q1]) / a_                                           # ≥ 0 — ще не пробили; скільки ATR до краю
                stood = float(((dist6 >= 0) & (dist6 <= 1.0)).mean()); retr = float(max(0.0, dist6.max()))
                hh = h[i - 24:i]; ll = l[i - 24:i]; cc = c[i - 24:i]
                pierce = bool((((hh > z["hi"]) & (cc <= z["hi"])) if sd > 0 else ((ll < z["lo"]) & (cc >= z["lo"]))).any())
                seg = [(l15[q6 + 8 * k_:q6 + 8 * (k_ + 1)].min() if sd > 0 else -h15[q6 + 8 * k_:q6 + 8 * (k_ + 1)].max()) for k_ in range(3)]; stairs = bool(seg[0] < seg[1] < seg[2])
                dow = pd.Timestamp(t[i] + 3600, unit="s", tz="UTC").tz_convert("Europe/Kyiv").weekday()
                rows.append((s, grp, g2, "P1" if y <= 2021 else ("P2" if y <= 2023 else "P3"), sd, out, int(out == "повернулась" and bars <= 3), usd,
                             "ривком" if sp >= 4 else "спокійно", "0" if saw == 0 else ("1–2" if saw <= 2 else "3+ (пиляли)"),
                             "здалеку" if stood < 0.3 else ("частково" if stood <= 0.7 else "стояла під рівнем"), "не відкочувала" if retr < 1.5 else ("середній" if retr <= 3 else "глибокий"),
                             "був прокол" if pierce else "без проколу", "сходинками" if stairs else "без сходинок", t[i]))
    print(s, len(days), flush=True)
E = pd.DataFrame(rows, columns=["sym", "g", "монета", "P", "sd", "out", "fake3", "usd", "швидкість", "пиляли", "стояла", "відкат", "прокол", "сходинки", "ts"])
CELLS = [(g, p) for g in "AB" for p in ("P1", "P2", "P3")]; mo = (E.ts.max() - E.ts.min()) / 86400 / 30.4
def line(nm, x):
    if len(x) < 30: return
    v = x.out.value_counts(normalize=True); cs = " | ".join(f"{100*(x[(x.g==g)&(x.P==p)].out=='дійшла').mean():.0f}%" if ((x.g == g) & (x.P == p)).sum() >= 50 else "—" for g, p in CELLS)
    print(f"  {nm:34s} n={len(x):6d} ({len(x)/mo:6.1f}/міс) | дійшла {100*v.get('дійшла',0):.0f}% · повернулась {100*v.get('повернулась',0):.0f}% (за 3 год {100*x.fake3.mean():.0f}%) | $ {x.usd.mean():+.2f} | дійшла по клітинках: {cs}")
print(f"\nПІДХІД ДО СТАРОГО РІВНЯ (30+ днів) ПЕРЕД ПРОБОЄМ: подій {len(E)}, монет {E.sym.nunique()}")
line("УСІ", E)
for f in ("швидкість", "пиляли", "стояла", "відкат", "прокол", "сходинки"):
    print(f"== {f}")
    for v, x in E.groupby(f): line(str(v), x)
print("== поєднання")
F = E["швидкість"] == "ривком"
for nm, m in (("ривком + пиляли 3+", F & (E["пиляли"] == "3+ (пиляли)")), ("ривком + без пиляння", F & (E["пиляли"] == "0")), ("ривком + стояла під рівнем", F & (E["стояла"] == "стояла під рівнем")), ("ривком + здалеку", F & (E["стояла"] == "здалеку")),
              ("ривком + був прокол", F & (E["прокол"] == "був прокол")), ("ривком + без проколу", F & (E["прокол"] == "без проколу")), ("спокійно + стояла + не відкочувала", ~F & (E["стояла"] == "стояла під рівнем") & (E["відкат"] == "не відкочувала")),
              ("спокійно + пиляли 3+", ~F & (E["пиляли"] == "3+ (пиляли)")), ("спокійно + без пиляння + здалеку", ~F & (E["пиляли"] == "0") & (E["стояла"] == "здалеку")), ("стояла + сходинками + не відкочувала", (E["стояла"] == "стояла під рівнем") & (E["сходинки"] == "сходинками") & (E["відкат"] == "не відкочувала"))):
    line(nm, E[m])
