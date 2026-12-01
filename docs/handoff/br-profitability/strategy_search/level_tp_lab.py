"""READ-ONLY. СИЛЬНИЙ РІВЕНЬ МІЖ ВХОДОМ І ЦІЛЛЮ (01.12.2026, власниця: «рівень — сильний, скільки разів підходили й відбивались; подивись на графік»: BTC — ціль 59 744 під рівнем
59 909 (41 день), ціна «наїлася» біля рівня й відкотилась). Ідея «ціна ходить від рівня до рівня; ціль — наступний рівень» — з матеріалів власниці (GERCHIK_LEVELS_UA.md); числа — ГІПОТЕЗА.
Записано ДО запуску.
РІВНІ: сильні денні зони Офісу (office_day_levels.find_levels за ≤ 800 днів ДО дня сигналу; touch ≥ 10 або w ≥ 3) — те саме, що фіолетові лінії на графіку.
ГРУПИ (LONG; SHORT дзеркально): «рівень на шляху» — сильна зона, нижній край якої вище входу + 0,3 R і нижче цілі; «рівень за ціллю впритул» — нижній край зони між ціллю і ціллю + 0,5 D;
  «чисто» — жодної сильної зони між входом і ціллю + 0,5 D. D = |ціль − вхід|.
ВАРІАНТИ для «рівень на шляху»: A як зараз · B ціль — перед рівнем (нижній край найближчої зони мінус 0,1% ціни), якщо це ≥ 1R від входу; інакше як зараз ·
  C половину закрити перед рівнем (як B), решту — до старої цілі (Stop Loss решти — у вхід після першої частини).
Оцінка: стоп першим; утримання як наживо (ІНТРАДЕЙ 48 год на 15-хв; СВІНГ 10 діб на 1 год). Ризик $10, комісія 0,10%.
«ПРАЦЮЄ» = краще за A в кожному році (n ≥ 30 у році) і t ≥ 2 (парна різниця). Для груп — показуємо $ на сигнал і частку цілей (без висновку «працює»).
Перемикачі як у after_tp_lab: ATP_FILE, ATP_W48, ATP_NAME. Використання: level_tp_lab.py CANDLES_DIR SIG.csv"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))
import numpy as np, pandas as pd
import office_day_levels as ol
CD, SIG = sys.argv[1], sys.argv[2]; FEE = 0.001; W48 = int(os.getenv("ATP_W48", "192")); FILE = os.getenv("ATP_FILE", "15m.csv"); NAME = os.getenv("ATP_NAME", "ІНТРАДЕЙ")
S = pd.read_csv(SIG); rows = []


def run(H, L, C, i0, i1, e, sl, tp, be_after=None):
    """LONG-координати; be_after — ціна, після якої Stop Loss переноситься у вхід (для C). → R."""
    risk = e - sl; s_ = sl
    for j in range(i0, min(i1, len(C))):
        if L[j] <= s_: return (s_ - e) / risk
        if H[j] >= tp: return (tp - e) / risk
        if be_after is not None and H[j] >= be_after: s_ = max(s_, e)
    j = min(i1, len(C)) - 1; return (C[j] - e) / risk


for sym, G in S.groupby("sym"):
    try: d = pd.read_csv(f"{CD}/{sym}/{FILE}", usecols=["open_time", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float); h0, l0, c0 = (d[k].to_numpy(float) for k in ("high", "low", "close"))
    dd = d.assign(day=(d.open_time // 86400) * 86400).groupby("day").agg(h=("high", "max"), l=("low", "min"), c=("close", "last"), o=("close", "first")).reset_index()
    days = [{"t": float(a), "o": float(o), "h": float(b), "l": float(c_), "c": float(e)} for a, o, b, c_, e in zip(dd.day, dd.o, dd.h, dd.l, dd.c)]; dts = np.array([x["t"] for x in days])
    cache = {}
    for q in G.itertuples(index=False):
        i0 = int(np.searchsorted(t, q.ts))
        if i0 >= len(t) - W48 or abs(t[i0] - q.ts) > (t[1] - t[0] if len(t) > 1 else 900): continue
        di = int(np.searchsorted(dts, q.ts // 86400 * 86400))
        if di < 120: continue
        if di not in cache: cache[di] = [z for z in ol.find_levels(days[max(0, di - 800):di]) if z["touch"] >= 10 or z["w"] >= 3]
        zs = cache[di]; sd = int(q.side)
        H, L, C = (h0, l0, c0) if sd > 0 else (-l0, -h0, -c0); e, sl, tp = q.e * sd, q.sl * sd, q.tp * sd; risk = e - sl; D = tp - e
        if risk <= 0 or D <= 0: continue
        near = sorted((z["lo"] if sd > 0 else -z["hi"]) for z in zs)                       # «ближній край» зони в LONG-координатах
        way = [x for x in near if e + 0.3 * risk < x < tp]; behind = [x for x in near if tp <= x <= tp + 0.5 * D]
        grp = "рівень на шляху" if way else ("рівень за ціллю впритул" if behind else "чисто")
        fee = FEE * q.e / risk; A = run(H, L, C, i0, i0 + W48, e, sl, tp); out = {"A": 10 * (A - fee)}
        if way:
            tpb = way[0] - 0.001 * abs(q.e)
            B = run(H, L, C, i0, i0 + W48, e, sl, tpb) if tpb - e >= risk else A; out["B"] = 10 * (B - fee)
            if tpb - e >= risk:
                r1 = run(H, L, C, i0, i0 + W48, e, sl, tpb); r2 = run(H, L, C, i0, i0 + W48, e, sl, tp, be_after=tpb) if r1 > 0 else r1
                out["C"] = 10 * (0.5 * r1 + 0.5 * r2 - fee)
            else: out["C"] = out["A"]
        rows.append(dict(y=pd.Timestamp(q.ts, unit="s").year, grp=grp, hit=A >= D / risk - 1e-9, **out))
X = pd.DataFrame(rows); ys = sorted(X.y.unique())
print(f"{NAME}: {len(X)} сигналів. Сильні рівні Офісу між входом і ціллю. $ на сигнал при ризику $10, комісія 0,10%.")
for g in ("чисто", "рівень за ціллю впритул", "рівень на шляху"):
    z = X[X.grp == g]
    print(f"  {g:26s} n={len(z):5d} ({100*len(z)/len(X):2.0f}%) · ${z.A.mean():+.2f} · до цілі {100*z.hit.mean():.0f}% · по роках: " + " | ".join(f"{y}: {z[z.y == y].A.mean():+.2f} ({(z.y == y).sum()})" for y in ys))
W = X[X.grp == "рівень на шляху"]
print("-- «рівень на шляху»: варіанти")
for c, nm in (("A", "як зараз"), ("B", "ціль перед рівнем"), ("C", "половину перед рівнем, решту до цілі (стоп у вхід)")):
    if c not in W: continue
    dlt = (W[c] - W.A); tt = dlt.mean() / (dlt.std() / np.sqrt(len(dlt))) if c != "A" and dlt.std() > 0 else 0.0
    by = [(y, W[W.y == y]) for y in ys]; ok = c != "A" and tt >= 2 and all(len(v) >= 30 and v[c].mean() > v.A.mean() for _, v in by)
    print(f"  {nm:52s} ${W[c].mean():+.2f} (t={tt:+.1f}) · по роках: " + " | ".join(f"{y}: {v[c].mean():+.2f}" for y, v in by) + ("   <<< ПРАЦЮЄ" if ok else ""))
