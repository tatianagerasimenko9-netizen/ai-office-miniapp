"""READ-ONLY. КЛАСИЧНИЙ ТЕХАНАЛІЗ ВІД РІВНІВ на аграрних ф'ючерсах проти крипто, металів, енергії, індексів (02.12.2026, власниця: «аналітик торгує аграрні по теханалізу —
перевір, як теханаліз працює на аграрних»). Записано ДО запуску. Правила — загальновідомі схеми (ЗОВНІШНЄ), числа — ГІПОТЕЗА.
ДАНІ (Yahoo): денні свічки за всю історію (аграрні, метали, енергія, індекси — з 2000; крипто — з 2014–2020) і 4-годинні з годинних за ≈2 роки.
РІВЕНЬ: точки розвороту (максимум/мінімум, вищий/нижчий за 5 барів з кожного боку; відомий лише після 5 барів); точки в межах 0,5 ATR(14) — один рівень;
  «сильний» — ≥ 2 торкання за останні 250 барів. Опора — найближчий сильний рівень під ціною, опір — над ціною.
СХЕМИ (LONG; SHORT дзеркально):
  S1 ВІДБІЙ: попередній бар закрився вище опори на ≥ 0,5 ATR; поточний бар торкнувся опори (мінімум ≤ опора + 0,25 ATR) і закрився вище неї та вище відкриття —
     вхід за закриттям, Stop Loss — мінімум бару або опора (нижче з двох) − 0,3 ATR; Take Profit 2R і 3R.
  S2 ПРОБІЙ: закриття вище опору (попереднє — ні) — вхід за закриттям, Stop Loss = опір − 1 ATR; Take Profit 3R.
  S3 ХИБНИЙ ПРОБІЙ: максимум бару вище опору + 0,1 ATR, а закриття нижче опору — SHORT за закриттям, Stop Loss = максимум + 0,2 ATR; Take Profit 2R і 3R.
  S4 ПРОБІЙ І ПОВЕРНЕННЯ: після S2 протягом 10 барів мінімум ≤ опір + 0,2 ATR і закриття вище опору — вхід за закриттям, Stop Loss = опір − 1 ATR; Take Profit 3R.
  Stop Loss від 0,2% до 8% ціни. Утримання: денні — 20 барів, 4 год — 30 барів; стоп першим; одна позиція на інструмент і схему. Ризик $10, комісія 0,10% (у дужках 0,02% — біржа CME).
«ПРАЦЮЄ» (денні) = t ≥ 2 загалом (додано ДО запуску на реальних даних: на випадковому блуканні S1/S4 давали +$1,8…3,4 при малих n) І група в плюсі в кожному періоді 2000–2009, 2010–2019, 2020–2026 при n ≥ 50 (крипто — лише 2020–2026, окремо). 4 год — у плюсі обидва роки (n ≥ 30).
Використання: ta_lab.py OUT.txt"""
import json, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
OUT = sys.argv[1]; lines = []
pr = lambda x="": (print(x, flush=True), lines.append(str(x)))
G = {"аграрні": "ZL=F ZS=F ZM=F ZC=F ZW=F KE=F KC=F CC=F SB=F CT=F LE=F HE=F OJ=F", "метали": "GC=F SI=F HG=F PL=F PA=F", "енергія": "CL=F NG=F HO=F RB=F",
     "індекси": "ES=F NQ=F YM=F", "крипто": "BTC-USD ETH-USD SOL-USD"}


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
    return None


def yf(tk, iv, rng):
    q_ = f"period1=946684800&period2={int(time.time())}" if rng == "max" else f"range={rng}"      # range=max Yahoo віддає місячними — тому явні дати
    raw = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?interval={iv}&{q_}")
    try:
        r = json.loads(raw)["chart"]["result"][0]; q = r["indicators"]["quote"][0]
        d = pd.DataFrame({"t": r["timestamp"], "o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"]}).dropna()
        d = d[(d.h >= d.l) & (d.c > 0)]
        return d
    except Exception: return None


def h4(d):
    d = d.copy(); d["b"] = (d.t // 14400) * 14400
    g = d.groupby("b").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")).reset_index()
    return g[g.n >= 2].rename(columns={"b": "t"})


def sim(H, L, C, i, sd, e, sl, tp, hold):
    risk = sd * (e - sl)
    for j in range(i + 1, min(len(C), i + 1 + hold)):
        if (L[j] <= sl) if sd > 0 else (H[j] >= sl): return -1.0, j
        if (H[j] >= tp) if sd > 0 else (L[j] <= tp): return sd * (tp - e) / risk, j
    j = min(len(C), i + 1 + hold) - 1; return sd * (C[j] - e) / risk, j


def study(d, hold):
    t = d.t.to_numpy(float); O, H, L, C = (d[k].to_numpy(float) for k in ("o", "h", "l", "c")); n = len(C); K = 5
    pc = np.r_[C[0], C[:-1]]; A = pd.Series(np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))).rolling(14).mean().to_numpy()
    piv = []                                                                          # (бар, підтверджено на барі, ціна)
    for i in range(K, n - K):
        if H[i] == H[i - K:i + K + 1].max(): piv.append((i, i + K, H[i]))
        if L[i] == L[i - K:i + K + 1].min(): piv.append((i, i + K, L[i]))
    piv.sort(key=lambda x: x[1]); res = []; busy = {}; brk = {1: [], -1: []}; p_i = 0; known = []
    for j in range(30, n - 1):
        while p_i < len(piv) and piv[p_i][1] <= j: known.append(piv[p_i]); p_i += 1
        a = A[j]
        if not a > 0: continue
        recent = [p for b, _, p in known if b >= j - 250]
        if len(recent) < 2: continue
        rs = np.sort(np.array(recent)); lv = []; grp = [rs[0]]
        for x in rs[1:]:
            if x - grp[-1] <= 0.5 * a: grp.append(x)
            else:
                if len(grp) >= 2: lv.append(float(np.mean(grp)))
                grp = [x]
        if len(grp) >= 2: lv.append(float(np.mean(grp)))
        if not lv: continue
        lv = np.array(lv); y = pd.Timestamp(t[j], unit="s").year
        def add(name, sd, e, sl, tps):
            if busy.get(name, -1) >= j: return
            risk = sd * (e - sl)
            if risk <= 0 or not (0.002 <= risk / e <= 0.08): return
            for k_ in tps:
                r, je = sim(H, L, C, j, sd, e, sl, e + sd * k_ * risk, hold)
                res.append((name, k_, y, r, risk / e)); busy[name] = max(busy.get(name, -1), je)
        for sd in (1, -1):
            # у LONG-сенсі: опора під ціною (для sd=1), опір над ціною (для sd=-1 дзеркально)
            if sd > 0:
                sup = lv[lv < C[j]].max() if (lv < C[j]).any() else None; resi = lv[lv > C[j - 1]].min() if (lv > C[j - 1]).any() else None
            else:
                sup = lv[lv > C[j]].min() if (lv > C[j]).any() else None; resi = lv[lv < C[j - 1]].max() if (lv < C[j - 1]).any() else None
            Hs, Ls, Cs, Cp, Os = (H[j], L[j], C[j], C[j - 1], O[j]) if sd > 0 else (-L[j], -H[j], -C[j], -C[j - 1], -O[j])
            if sup is not None:
                s_ = sup * sd
                if Cp >= s_ + 0.5 * a and Ls <= s_ + 0.25 * a and Cs > s_ and Cs > Os:
                    add("S1 відбій", sd, C[j], sd * (min(Ls, s_) - 0.3 * a), (2, 3))
            if resi is not None:
                r_ = resi * sd
                if Cs > r_ and Cp <= r_:
                    add("S2 пробій", sd, C[j], sd * (r_ - a), (3,)); brk[sd].append((j, resi))
                if Hs > r_ + 0.1 * a and Cs < r_ and Cp < r_:
                    add("S3 хибний пробій", -sd, C[j], sd * (Hs + 0.2 * a), (2, 3))
            for (b, lvl) in list(brk[sd]):
                if j - b > 10: brk[sd].remove((b, lvl)); continue
                if j > b:
                    l_ = lvl * sd
                    if Ls <= l_ + 0.2 * a and Cs > l_:
                        add("S4 пробій і повернення", sd, C[j], sd * (l_ - a), (3,)); brk[sd].remove((b, lvl))
    return res


def per_day(y): return "2000–09" if y < 2010 else ("2010–19" if y < 2020 else "2020–26")


def one(job):
    tk, tf = job
    if tf == "1d": d = yf(tk, "1d", "max"); d = d[d.t >= 946684800] if d is not None else None; hold = 20
    else: d = yf(tk, "1h", "730d"); d = h4(d) if d is not None else None; hold = 30
    if d is None or len(d) < 400: return tk, tf, []
    return tk, tf, study(d, hold)


jobs = [(tk, tf) for g in G.values() for tk in g.split() for tf in ("1d", "4h")]
with ThreadPoolExecutor(8) as ex: R = list(ex.map(one, jobs))
rows = [(tk, tf, *r) for tk, tf, rr in R for r in rr]
X = pd.DataFrame(rows, columns=["tk", "tf", "set", "tp", "y", "r", "rp"])
grp = {tk: g for g, s in G.items() for tk in s.split()}; X["g"] = X.tk.map(grp)
X["u"] = 10 * (X.r - 0.001 / X.rp); X["u2"] = 10 * (X.r - 0.0002 / X.rp)
now_y = pd.Timestamp.utcnow().year
pr("КЛАСИЧНИЙ ТЕХАНАЛІЗ ВІД РІВНІВ. $ на угоду при ризику $10, комісія 0,10% (у дужках 0,02%). Денні: періоди 2000–09 | 2010–19 | 2020–26. 4 год: рік 1 | рік 2.")
found = []
for tf in ("1d", "4h"):
    Z = X[X.tf == tf]
    if not len(Z): continue
    if tf == "1d": Z = Z.assign(P=Z.y.map(per_day)); PS = ["2000–09", "2010–19", "2020–26"]
    else:
        cut = Z.y.max() - 1; Z = Z.assign(P=np.where(Z.y > cut, "рік 2", "рік 1")); PS = ["рік 1", "рік 2"]
    pr(f"\n######## {'ДЕННІ свічки' if tf == '1d' else '4-ГОДИННІ свічки (≈2 роки)'}")
    for (s, k_), W in Z.groupby(["set", "tp"]):
        pr(f"-- {s} · Take Profit {k_}R")
        for g in G:
            z = W[W.g == g]
            if not len(z): continue
            cells = []; ok = True; cnt = 0
            for p in PS:
                v = z[z.P == p].u
                if len(v) >= (50 if tf == "1d" else 30): cells.append(f"{v.mean():+.2f} ({len(v)})"); ok &= v.mean() > 0; cnt += 1
                else: cells.append(f"— ({len(v)})")
            need = (1 if g == "крипто" else len(PS)) if tf == "1d" else len(PS)
            tt = z.u.mean() / (z.u.std() / np.sqrt(len(z))) if len(z) > 2 and z.u.std() > 0 else 0.0
            ok = ok and cnt >= need and tt >= 2
            pr(f"  {g:8s} n={len(z):5d} · ${z.u.mean():+.2f} (${z.u2.mean():+.2f}) t={tt:+.1f} · до цілі {100*(z.r >= k_ - 1e-9).mean():3.0f}% | " + " | ".join(cells) + ("   <<< ПРАЦЮЄ" if ok else ""))
            if ok: found.append(f"{tf} · {s} · {k_}R · {g}")
    if tf == "1d":
        A_ = Z[(Z.g == "аграрні")]
        pr("-- аграрні по інструментах (денні, усі схеми разом, $ на угоду):")
        for tk, z in A_.groupby("tk"): pr(f"  {tk:6s} n={len(z):4d} · ${z.u.mean():+.2f}")
pr("\nПРАЦЮЄ: " + ("; ".join(found) if found else "НІЧОГО"))
open(OUT, "w").write("\n".join(lines) + "\n")
