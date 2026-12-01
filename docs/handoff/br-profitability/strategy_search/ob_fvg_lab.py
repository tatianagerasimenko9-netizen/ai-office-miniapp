"""READ-ONLY. ОРДЕР-БЛОКИ (OB) і «ДІРКИ В ЦІНІ» (FVG) на історії (01.12.2026, прохання власниці після демо chartsgg: «прожени спочатку на історії»).
Джерело ідеї — ЗОВНІШНЄ (Smart Money Concepts, демо chartsgg; у наданих власницею матеріалах цих правил немає). Усі числа нижче — ГІПОТЕЗА (наша автоматизація), записані ДО запуску.
Дані: 15-хвилинки Binance USDT-M → бари H1 і H4. 42 наші монети (група A) + 30 інших (група B), 2020–2026. Періоди: P1 2020–21, P2 2022–23, P3 2024–26. ATR(14) того ж таймфрейму.

FVG (бичачий; ведмежий — дзеркально): три свічки i-2, i-1, i, де low[i] > high[i-2] (між ними «дірка»). Зона = [high[i-2], low[i]].
  Розмір дірки ≥ 0,3 ATR. Свічка i-1 — «поштовх»: тіло ≥ 1 ATR.
  Вхід — ліміт на верхньому краї зони (low[i]), коли ціна ВПЕРШЕ повертається в дірку протягом 48 барів. Stop Loss — нижній край зони (high[i-2]) мінус 0,1 ATR.
OB (бичачий; ведмежий — дзеркально): бар i закрився вище найвищого максимуму попередніх 20 барів (злам структури), і рух за 3 бари до i ≥ 2 ATR.
  Ордер-блок = остання червона свічка (close < open) серед 10 барів перед поштовхом. Зона = [low, high] цієї свічки.
  Вхід — ліміт на верхньому краї блоку, коли ціна ВПЕРШЕ повертається в блок протягом 72 барів. Stop Loss — нижній край блоку мінус 0,1 ATR.
Для обох: Stop Loss від 0,2% до 6% ціни, інакше пропуск; якщо до повернення ціна вже пройшла +3R від входу — пропуск («пішла без нас»).
  Take Profit 2R і 3R; утримання до 96 барів; у бар входу стоп рахується першим, далі в спірному барі — стоп першим. Ризик $10. Комісія 0,10% за круг (у дужках 0,04% — вхід лімітом).
РОЗРІЗИ: таймфрейм; напрям; за трендом (ціна вище/нижче MA200 того ж ТФ) чи проти; FVG — розмір дірки (0,3–0,7 / 0,7–1,5 / 1,5+ ATR); вік до повернення (≤ 6 / 7–24 / 25+ барів).
КОНТРОЛЬ (щоб відрізнити зону від випадковості): той самий вхід і стоп, але зона зсунута на свою висоту в бік від ціни (там, де «нічого немає»).
«ПРАЦЮЄ» = плюс у всіх 6 клітинках (A, B × P1, P2, P3) при n ≥ 50 і краще за контроль. Інакше — НЕ ПІДТВЕРДЖЕНО.
Використання: ob_fvg_lab.py CANDLES_DIR S42"""
import os, sys
import numpy as np, pandas as pd
from numba import njit
D, S42 = sys.argv[1], set(sys.argv[2].split(","))
HOLD = 96; FEE = 0.001; FEEM = 0.0004


@njit(cache=False)
def run(H, L, C, O, A, M, kind, shift):
    """kind 0 = FVG, 1 = OB. Лише бичачі (ведмежі — через дзеркальні масиви). shift=1 — контроль (зона зсунута вниз на свою висоту)."""
    n = len(C); out = []
    last_hh = np.empty(n)
    for i in range(n):
        lo = max(0, i - 20); m = -1e18
        for k in range(lo, i): m = max(m, H[k])
        last_hh[i] = m
    for i in range(30, n - 2):
        a = A[i]
        if not a > 0: continue
        zlo = 0.0; zhi = 0.0; ok = False; wait = 48; gap = 0.0
        if kind == 0:
            if L[i] > H[i - 2] and (L[i] - H[i - 2]) >= 0.3 * a and abs(C[i - 1] - O[i - 1]) >= a:
                zlo = H[i - 2]; zhi = L[i]; ok = True; gap = (zhi - zlo) / a
        else:
            wait = 72
            if C[i] > last_hh[i] and C[i] - C[i - 3] >= 2 * a:
                for k in range(i - 1, max(i - 11, 0), -1):
                    if C[k] < O[k]:
                        zlo = L[k]; zhi = H[k]; ok = zhi > zlo; break
        if not ok: continue
        if shift == 1:
            h = zhi - zlo; zhi = zlo - 0.1 * a; zlo = zhi - h
        e = zhi; sl = zlo - 0.1 * a; risk = e - sl
        if risk <= 0: continue
        rp = risk / abs(e)
        if rp < 0.002 or rp > 0.06: continue
        j0 = -1
        for j in range(i + 1, min(n, i + 1 + wait)):
            if H[j] >= e + 3 * risk: break
            if L[j] <= e: j0 = j; break
        if j0 < 0: continue
        r2 = 0.0; r3 = 0.0; d2 = False; d3 = False
        if L[j0] <= sl:
            r2 = -1.0; r3 = -1.0; d2 = True; d3 = True
        end = min(n, j0 + 1 + HOLD)
        for j in range(j0 + 1, end):
            if d2 and d3: break
            if L[j] <= sl:
                if not d2: r2 = -1.0; d2 = True
                if not d3: r3 = -1.0; d3 = True
                break
            if not d2 and H[j] >= e + 2 * risk: r2 = 2.0; d2 = True
            if not d3 and H[j] >= e + 3 * risk: r3 = 3.0; d3 = True
        if not d2: r2 = (C[end - 1] - e) / risk
        if not d3: r3 = (C[end - 1] - e) / risk
        tr = 1 if C[i] > M[i] else 0
        out.append((float(i), float(j0), r2, r3, rp, float(tr), gap))
    return out


rows = []
for s in sorted(x for x in os.listdir(D) if os.path.exists(f"{D}/{x}/15m.csv")):
    if s in ("XAUUSDT", "XAGUSDT"): continue
    d = pd.read_csv(f"{D}/{s}/15m.csv", usecols=["open_time", "open", "high", "low", "close"]).drop_duplicates("open_time").sort_values("open_time")
    grp = "A" if s in S42 else "B"
    for tf, sec, need in (("H1", 3600, 4), ("H4", 14400, 16)):
        g = d.groupby(d.open_time // sec * sec).agg(n=("close", "size"), o=("open", "first"), h=("high", "max"), l=("low", "min"), c=("close", "last")).reset_index(); g = g[g.n == need]
        t = g.open_time.to_numpy(float); o, h, l, c = (g[k].to_numpy(float) for k in ("o", "h", "l", "c"))
        if len(c) < 400: continue
        pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy(); A = np.nan_to_num(A)
        yr = pd.to_datetime(t, unit="s").year.to_numpy()
        for side in (1, -1):
            H, L, C, O = (h, l, c, o) if side > 0 else (-l, -h, -c, -o)
            M = pd.Series(C).rolling(200).mean().to_numpy(); M = np.where(np.isnan(M), np.inf, M)
            for kind, kn in ((0, "FVG"), (1, "OB")):
                for sh in (0, 1):
                    for i, j0, r2, r3, rp, tr, gap in run(H, L, C, O, A, M, kind, sh):
                        rows.append((s, grp, tf, kn, sh, side, int(yr[int(i)]), int(j0 - i), r2, r3, rp, int(tr), gap))
    print(s, len(rows), flush=True)

X = pd.DataFrame(rows, columns=["sym", "g", "tf", "kind", "ctrl", "side", "y", "age", "r2", "r3", "rp", "trend", "gap"])
X["P"] = np.where(X.y <= 2021, "P1", np.where(X.y <= 2023, "P2", "P3"))
for k in (2, 3):
    X[f"u{k}"] = 10 * (X[f"r{k}"] - FEE / X.rp); X[f"m{k}"] = 10 * (X[f"r{k}"] - FEEM / X.rp)
CELLS = [(g, p) for g in "AB" for p in ("P1", "P2", "P3")]
months = (pd.Timestamp("2026-11-01") - pd.Timestamp("2020-01-01")).days / 30.4


def line(nm, x, ctrl, col="u2"):
    cs = []; ok = True
    for g, p in CELLS:
        z = x[(x.g == g) & (x.P == p)][col]
        if len(z) < 50: cs.append(f"— ({len(z)})"); ok = False
        else: cs.append(f"{z.mean():+.2f} ({len(z)})"); ok &= z.mean() > 0
    cm = ctrl[col].mean() if len(ctrl) else np.nan; ok &= (x[col].mean() > cm) if cm == cm else False
    mc = "m" + col[1:]
    return f"  {nm:44s} n={len(x):6d} ({len(x)/months:5.0f}/міс) до Take Profit {100*(x['r'+col[1:]] >= int(col[1:])).mean():3.0f}% · Stop Loss {100*(x['r'+col[1:]] <= -1).mean():3.0f}% · ${x[col].mean():+.2f} (лімітом {x[mc].mean():+.2f}) · контроль ${cm:+.2f} | " + " | ".join(cs) + ("   <<< ПРАЦЮЄ" if ok else "")


print(f"ОРДЕР-БЛОКИ і FVG: записів {len(X)}, монет {X.sym.nunique()}. $ на угоду при ризику $10, комісія 0,10%. Клітинки: A·P1 | A·P2 | A·P3 | B·P1 | B·P2 | B·P3")
found = []
for tf in ("H1", "H4"):
    for kn in ("FVG", "OB"):
        Z = X[(X.tf == tf) & (X.kind == kn) & (X.ctrl == 0)]; Cz = X[(X.tf == tf) & (X.kind == kn) & (X.ctrl == 1)]
        print(f"\n######## {kn} · {tf}")
        for col, tg in (("u2", "Take Profit 2R"), ("u3", "Take Profit 3R")):
            print(f"-- {tg}")
            for nm, m, mc in (("усі", Z.side != 0, Cz.side != 0), ("LONG", Z.side > 0, Cz.side > 0), ("SHORT", Z.side < 0, Cz.side < 0),
                              ("за трендом MA200", Z.trend == 1, Cz.trend == 1), ("проти тренду", Z.trend == 0, Cz.trend == 0),
                              ("повернулась швидко (≤ 6 барів)", Z.age <= 6, Cz.age <= 6), ("повернулась за 7–24", (Z.age > 6) & (Z.age <= 24), (Cz.age > 6) & (Cz.age <= 24)), ("повернулась пізно (25+)", Z.age > 24, Cz.age > 24),
                              ("за трендом + швидко", (Z.trend == 1) & (Z.age <= 6), (Cz.trend == 1) & (Cz.age <= 6))):
                s_ = line(nm, Z[m], Cz[mc], col); print(s_)
                if "ПРАЦЮЄ" in s_: found.append(f"{kn} {tf} {tg} · {nm}")
            if kn == "FVG":
                for nm, lo, hi in (("дірка 0,3–0,7 ATR", .3, .7), ("дірка 0,7–1,5 ATR", .7, 1.5), ("дірка 1,5+ ATR", 1.5, 99)):
                    s_ = line(nm, Z[(Z.gap >= lo) & (Z.gap < hi)], Cz, col); print(s_)
                    if "ПРАЦЮЄ" in s_: found.append(f"{kn} {tf} {tg} · {nm}")
print("\nПРАЦЮЄ (плюс у всіх 6 клітинках і краще за контроль): " + ("; ".join(found) if found else "НІЧОГО"))
