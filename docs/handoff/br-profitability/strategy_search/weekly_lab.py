"""READ-ONLY. ТИЖНЕВИЙ ТЕХАНАЛІЗ: фігури («голова і плечі», перевернута, трикутники, прямокутник, клини, прапор, вимпел) і пробій рівня з ЗАКРІПЛЕННЯМ на тижневих свічках
(02.12.2026, власниця: «аналітик торгує від тижневого таймфрейму: голова і плечі, перевернута, пробій рівня, закріплення під рівнем»). Записано ДО запуску.
Фігури — наш детектор office_bulkowski (Булковскі з матеріалів власниці + ЗОВНІШНЄ; реалізація — наша), умови входу/стопу/цілі — як у patterns_lab.py (ГІПОТЕЗА):
  вхід на відкритті наступного тижня після закриття за межею (шия / лінія фігури); Stop Loss — за протилежну межу фігури (або екстремум 20 тижнів); ціль — measure rule, не менше 3R; до 26 тижнів.
ЗАКРІПЛЕННЯ: сильний рівень (точки розвороту 3 тижні з кожного боку, ≥ 2 торкання в межах 0,5 ATR за 150 тижнів); тиждень закрився за рівнем, і НАСТУПНИЙ тиждень теж закрився за ним →
  вхід на відкритті третього тижня; Stop Loss = рівень ∓ 1 ATR(14 тижнів); Take Profit 3R; до 26 тижнів. «Закріплення під рівнем» — дзеркально (SHORT).
ДАНІ: Yahoo, денні з 2000 → тижні (пн–нд). Групи: аграрні (13), метали (5), енергія (4), індекси (3), крипто (BTC з 2014, ETH з 2017, SOL з 2020). Ризик $10, комісія 0,10% (у дужках 0,02% — CME).
ДОПОВНЕННЯ (після першого запуску, ДО другого): майже всі LONG у плюсі, всі SHORT у мінусі — можливо, просто ріст цін за 26 років. КОНТРОЛЬ: для кожної угоди —
  така сама угода (той самий бік, той самий стоп у % і ціль у R) у випадковий тиждень того самого інструмента (зерно 11). «ПРАЦЮЄ» додатково вимагає: краще за контроль (t ≥ 2 для різниці).
«ПРАЦЮЄ» = t ≥ 2 і плюс у кожному з періодів 2000–09, 2010–19, 2020–26 з n ≥ 20 (крипто — лише 2014+ разом). Стоп першим у спірному тижні.
Використання: weekly_lab.py OUT.txt"""
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))
import numpy as np, pandas as pd
import office_bulkowski as B
OUT = sys.argv[1]; lines = []; LOOK = 80; HOLD = 26
pr = lambda x="": (print(x, flush=True), lines.append(str(x)))
G = {"аграрні": "ZL=F ZS=F ZM=F ZC=F ZW=F KE=F KC=F CC=F SB=F CT=F LE=F HE=F OJ=F", "метали": "GC=F SI=F HG=F PL=F PA=F", "енергія": "CL=F NG=F HO=F RB=F",
     "індекси": "ES=F NQ=F YM=F", "крипто": "BTC-USD ETH-USD SOL-USD"}
KN = {"head_shoulders": "голова і плечі", "inv_head_shoulders": "перевернута голова і плечі", "ascending_triangle": "висхідний трикутник", "descending_triangle": "низхідний трикутник",
      "symmetric_triangle": "симетричний трикутник", "rectangle": "прямокутник", "rising_wedge": "висхідний клин", "falling_wedge": "спадний клин", "flag": "прапор", "pennant": "вимпел", "fix": "пробій із закріпленням"}


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
    return None


def weekly(tk):
    raw = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?interval=1d&period1=946684800&period2={int(time.time())}")
    try:
        r = json.loads(raw)["chart"]["result"][0]; q = r["indicators"]["quote"][0]
        d = pd.DataFrame({"t": pd.to_datetime(r["timestamp"], unit="s"), "o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"]}).dropna()
        d = d[(d.h >= d.l) & (d.c > 0)].set_index("t")
        w = d.resample("W-SUN").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
        return w
    except Exception: return None


def walk(h, l, c, i0, side, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + HOLD)):
        if (l[j] <= sl) if side > 0 else (h[j] >= sl): return -1.0, j
        if (h[j] >= tp) if side > 0 else (l[j] <= tp): return side * (tp - e) / risk, j
    j = min(len(c) - 1, i0 + HOLD - 1); return side * (c[j] - e) / risk, j


def study(tk):
    w = weekly(tk)
    if w is None or len(w) < LOOK + 30: return []
    t = w.index; o, h, l, c = (w[k].to_numpy(float) for k in ("o", "h", "l", "c")); n = len(c)
    pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    dicts = [{"open": o[k], "high": h[k], "low": l[k], "close": c[k], "ts": float(t[k].timestamp())} for k in range(n)]
    out = []; busy = {}; rng = np.random.default_rng(11)
    def take(kind, side, i, sl, tg=None):
        if i + 1 >= n or i < busy.get(kind, 0): return
        e = o[i + 1]; risk = (e - sl) * side
        if risk <= 0 or not (0.003 <= risk / e <= 0.35): return
        meas = abs(tg - e) if tg is not None and (tg - e) * side > 0 else 0.0
        tp = e + side * max(3 * risk, meas); R, je = walk(h, l, c, i + 1, side, e, sl, tp)
        k = int(rng.integers(LOOK, n - 2)); e2 = o[k + 1]; rk2 = e2 * risk / e; Rc, _ = walk(h, l, c, k + 1, side, e2, e2 - side * rk2, e2 + side * (tp - e) / risk * rk2)
        busy[kind] = je + 1; out.append((kind, side, t[i + 1].year, R, risk / e, Rc))
    # пивоти для рівнів
    K = 3; piv = []
    for i in range(K, n - K):
        if h[i] == h[i - K:i + K + 1].max(): piv.append((i, h[i]))
        if l[i] == l[i - K:i + K + 1].min(): piv.append((i, l[i]))
    for i in range(LOOK, n - 2):
        a = float(A[i]) if A[i] == A[i] else 0.0
        if a <= 0: continue
        win = dicts[i - LOOK + 1:i + 1]; now = len(win) - 1
        try: res = B.head_shoulders(win, a) + B.triangles_rectangle(win, a) + B.flags(win, a)
        except Exception: res = []
        for r in res:
            if not r.get("confirmed") or r.get("confirm_idx") != now: continue
            side = 1 if r["side"] == "LONG" else -1; li = r.get("lines_idx") or []
            sl = (li[1][1][1] if side > 0 else li[0][1][1]) if len(li) >= 2 else (float(np.min(l[i - 19:i + 1])) if side > 0 else float(np.max(h[i - 19:i + 1])))
            take(r["kind"], side, i, sl, r.get("target"))
        # закріплення за рівнем: тиждень i-1 закрився за рівнем, тиждень i — теж; i-2 — ще ні
        recent = sorted(p for b, p in piv if i - 150 <= b <= i - 1 - K)
        if len(recent) < 2: continue
        lv = []; grp = [recent[0]]
        for x in recent[1:]:
            if x - grp[-1] <= 0.5 * a: grp.append(x)
            else:
                if len(grp) >= 2: lv.append(float(np.mean(grp)))
                grp = [x]
        if len(grp) >= 2: lv.append(float(np.mean(grp)))
        for L_ in lv:
            if c[i - 2] <= L_ < c[i - 1] and c[i] > L_: take("fix", 1, i, L_ - a)
            if c[i - 2] >= L_ > c[i - 1] and c[i] < L_: take("fix", -1, i, L_ + a)
    return [(tk, *x) for x in out]


with ThreadPoolExecutor(8) as ex: R = [r for rr in ex.map(study, [tk for s in G.values() for tk in s.split()]) for r in rr]
X = pd.DataFrame(R, columns=["tk", "kind", "side", "y", "r", "rp", "rc"]); grp = {tk: g for g, s in G.items() for tk in s.split()}; X["g"] = X.tk.map(grp)
X["u"] = 10 * (X.r - 0.001 / X.rp); X["uc"] = 10 * (X.rc - 0.001 / X.rp); X["u2"] = 10 * (X.r - 0.0002 / X.rp); X["P"] = np.where(X.y < 2010, "2000–09", np.where(X.y < 2020, "2010–19", "2020–26"))
pr("ТИЖНЕВИЙ ТЕХАНАЛІЗ (фігури і закріплення за рівнем). $ на угоду при ризику $10, комісія 0,10% (у дужках 0,02%). Періоди 2000–09 | 2010–19 | 2020–26.")
found = []
for (kind, side), W in X.groupby(["kind", "side"]):
    pr(f"\n-- {KN.get(kind, kind)} · {'LONG' if side > 0 else 'SHORT'}")
    for g in G:
        z = W[W.g == g]
        if len(z) < 10: continue
        tt = z.u.mean() / (z.u.std() / np.sqrt(len(z))) if z.u.std() > 0 else 0.0
        dd = z.u - z.uc; tc = dd.mean() / (dd.std() / np.sqrt(len(dd))) if dd.std() > 0 else 0.0
        cells = []; ok = tt >= 2 and tc >= 2
        for p in ("2000–09", "2010–19", "2020–26"):
            v = z[z.P == p].u
            if len(v) >= 20: cells.append(f"{v.mean():+.2f} ({len(v)})"); ok &= v.mean() > 0
            else:
                cells.append(f"— ({len(v)})")
                if g != "крипто": ok = False
        pr(f"  {g:8s} n={len(z):4d} · ${z.u.mean():+.2f} (${z.u2.mean():+.2f}) t={tt:+.1f} · навмання ${z.uc.mean():+.2f} (різниця t={tc:+.1f}) · до цілі {100*(z.r >= 2.999).mean():3.0f}% | " + " | ".join(cells) + ("   <<< ПРАЦЮЄ" if ok else ""))
        if ok: found.append(f"{KN.get(kind, kind)} {'LONG' if side > 0 else 'SHORT'} · {g}")
A_ = X[X.g == "аграрні"]
pr("\nАграрні: усі фігури й закріплення разом по інструментах ($ на угоду, угод):")
for tk, z in A_.groupby("tk"): pr(f"  {tk:6s} ${z.u.mean():+.2f} ({len(z)})")
pr("\nПРАЦЮЄ: " + ("; ".join(found) if found else "НІЧОГО"))
open(OUT, "w").write("\n".join(lines) + "\n")
