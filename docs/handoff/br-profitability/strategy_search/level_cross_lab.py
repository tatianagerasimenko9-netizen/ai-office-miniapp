"""READ-ONLY. СПОВІЩЕННЯ «РІВЕНЬ ЗЛАМАНО» НА ІСТОРІЇ: що було після того, як година закрилась за сильним денним рівнем (29.11.2026, питання власниці перед увімкненням сповіщень).
Записано ДО запуску. ГІПОТЕЗА (наша автоматизація). Нічого не вмикає.
ПОДІЯ — та сама, що рахує Офіс наживо (office_day_levels.hour_cross): сильна денна зона (спирались ≥ 10 днів або річний екстремум), рівні перераховані на кожен день лише за минулим;
  година закрилась ЗА зоною, а попередня — ні. Одна подія на зону на день. H1, 42 наші монети (A) + 30 інших (B), 2020–2026.
ЩО ДИВИМОСЬ після події (до 7 діб):
  ДІЙШЛА   — ціна торкнулась наступного сильного рівня в бік пробою РАНІШЕ, ніж година закрилась назад за зламаним рівнем (по той бік зони);
  ПОВЕРНУЛАСЬ — година закрилась назад за рівнем раніше; окремо — повернулась уже за перші 3 години («хибний пробій»);
  НІЧОГО   — за 7 діб ні те, ні те. Події без наступного рівня або з ціллю ближче 0,5% не рахуємо.
  Гроші: вхід на закритті години пробою, вихід — на цілі (наступний рівень) або на закритті години повернення (за ціною закриття), або через 7 діб; ризик $10 = відстань до дальнього краю зони; комісія 0,10%.
РОЗРІЗИ (усі показано): швидкість (рух за 6 год у бік пробою: < 2 ATR повільно, 2–4 середньо, ≥ 4 ривком); напрям; день (ср–пт / інші); монета (BTC/ETH, топ-12, решта наших, 30 інших);
  скільки днів спирались на рівень (< 30 / 30+); відстань до цілі (< 3% / 3–7% / > 7%); за трендом 200 діб / проти.
«ТРИМАЄТЬСЯ» = різниця між корзинами того самого знаку в усіх 6 клітинках (A, B × P1 2020–21, P2 2022–23, P3 2024–26).
Використання: level_cross_lab.py CANDLES_DIR S42"""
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
    A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    dc = np.array([x["c"] for x in days]); ma200 = pd.Series(dc).rolling(200).mean().to_numpy()
    grp = "A" if s in S42 else "B"; g2 = "BTC/ETH" if s in ("BTCUSDT", "ETHUSDT") else ("топ-12" if s in T12 else ("решта наших" if s in S42 else "30 інших"))
    for di in range(400, len(days)):
        day0 = days[di]["t"]; a = int(np.searchsorted(t, day0)); b = int(np.searchsorted(t, day0 + 86400))
        if b - a < 20 or a < 20: continue
        lv = [z for z in ol.find_levels(days[max(0, di - 800):di]) if z["touch"] >= 10 or z["w"] >= 3]
        if not lv: continue
        up200 = int(c[a - 1] > ma200[di - 1]) if ma200[di - 1] == ma200[di - 1] else -1; done = set()
        for i in range(a, b):
            if not A[i] > 0 or i + HOLD >= n or i < 8: continue
            for zi, z in enumerate(lv):
                sd = -1 if (pc[i] >= z["lo"] and c[i] < z["lo"]) else (1 if (pc[i] <= z["hi"] and c[i] > z["hi"]) else 0)
                if not sd or (zi, sd) in done: continue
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
                dow = pd.Timestamp(t[i] + 3600, unit="s", tz="UTC").tz_convert("Europe/Kyiv").weekday()
                rows.append((s, grp, g2, "P1" if y <= 2021 else ("P2" if y <= 2023 else "P3"), sd, out, int(out == "повернулась" and bars <= 3), usd,
                             "ривком" if sp >= 4 else ("середньо" if sp >= 2 else "повільно"), "ср–пт" if dow in (2, 3, 4) else "інші дні", "30+ днів" if z["touch"] >= 30 else "< 30 днів",
                             "< 3%" if dist < 0.03 else ("3–7%" if dist <= 0.07 else "> 7%"), "за трендом" if (up200 >= 0 and (sd > 0) == (up200 == 1)) else "проти тренду", t[i]))
    print(s, len(days), flush=True)
E = pd.DataFrame(rows, columns=["sym", "g", "монета", "P", "sd", "out", "fake3", "usd", "швидкість", "день", "рівень", "до цілі", "тренд", "ts"]); E["напрям"] = np.where(E.sd > 0, "вгору", "вниз")
CELLS = [(g, p) for g in "AB" for p in ("P1", "P2", "P3")]; mo = (E.ts.max() - E.ts.min()) / 86400 / 30.4
def line(nm, x):
    if len(x) < 30: return
    v = x.out.value_counts(normalize=True); cs = " | ".join(f"{100*(x[(x.g==g)&(x.P==p)].out=='дійшла').mean():.0f}%" if ((x.g == g) & (x.P == p)).sum() >= 50 else "—" for g, p in CELLS)
    print(f"  {nm:26s} n={len(x):6d} ({len(x)/mo:6.1f}/міс) | дійшла {100*v.get('дійшла',0):.0f}% · повернулась {100*v.get('повернулась',0):.0f}% (з них за 3 год {100*x.fake3.mean():.0f}%) · нічого {100*v.get('нічого',0):.0f}% | $ {x.usd.mean():+.2f} | дійшла по клітинках: {cs}")
print(f"\nСПОВІЩЕННЯ «РІВЕНЬ ЗЛАМАНО» НА ІСТОРІЇ: подій {len(E)}, монет {E.sym.nunique()}; на 42 наших — {len(E[E.g=='A'])/mo:.0f} на місяць ({len(E[E.g=='A'])/mo/30.4:.1f} на день)")
line("УСІ", E)
for f in ("швидкість", "напрям", "день", "монета", "рівень", "до цілі", "тренд"):
    print(f"== {f}")
    for v, x in E.groupby(f): line(str(v), x)
print("== поєднання")
for nm, m in (("ривком + ср–пт", (E["швидкість"] == "ривком") & (E["день"] == "ср–пт")), ("ривком + рівень 30+", (E["швидкість"] == "ривком") & (E["рівень"] == "30+ днів")), ("ривком + вниз", (E["швидкість"] == "ривком") & (E.sd < 0)),
              ("ривком + вгору", (E["швидкість"] == "ривком") & (E.sd > 0)), ("повільно + рівень < 30", (E["швидкість"] == "повільно") & (E["рівень"] == "< 30 днів")), ("BTC/ETH ривком", (E["монета"] == "BTC/ETH") & (E["швидкість"] == "ривком")),
              ("BTC/ETH не ривком", (E["монета"] == "BTC/ETH") & (E["швидкість"] != "ривком"))):
    line(nm, E[m])
