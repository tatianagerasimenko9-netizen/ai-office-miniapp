"""READ-ONLY. БОКОВИК І ЗМІНА ТРЕНДУ (05.12.2026, власниця: «боковик — прямокутник або канал, ходить від краю до краю з виносом за межі, пружина; знайди закономірності,
коли ринок уже міняє тренд — RSI, показники, індекс жадності — перевір на історії»). Записано ДО запуску. ГІПОТЕЗА (усі числа — наші).
ДЖЕРЕЛА ПРАВИЛ: D-FALSE-BREAK (Дарія: винос за межу → немає закріплення → повернення → реакція/підтверджувальна свічка → вхід; інвалідація за екстремумом виносу; ціль —
  протилежна сильна межа; R:R ≥ 1:2); межі боковика — одна з «5 зон пасток» (кадр 222); D-WYCKOFF-CONTEXT (накопичення — після зниження, перерозподіл — після росту; числових умов
  у джерелах немає); «злам тренду» (кадр 229) і CHoCH (кадр 91: HL→LL / LH→HH). ADX, Choppiness, RSI, MA50/200, індекс страху і жадібності, funding — ЗОВНІШНЄ.
ДАНІ: 42 монети СВІНГ, годинні свічки Binance USDT-M 2020-09…2026-11 → 4 год і доба; індекс страху і жадібності — api.alternative.me (з 2018); funding — data/funding.
ВИТРАТИ: комісія 0,10% + гірше виконання 0,05% (+0,05% на стопах); ризик $10; стоп першим у спірному барі.
A. ТОРГІВЛЯ БОКОВИКА (4 год). Коробка за N ∈ {30, 60} попередніх барів: верх = max high, низ = min low; ширина 3…12 ATR(14); ≥ 2 торкання верху і ≥ 2 низу (у межах 0,25 ATR,
  торкання різні, якщо між ними ≥ 3 бари); прямота руху ER(N) < 0,3 (ходить туди-сюди).
  A1 «ПРУЖИНА»: бар заходить нижче низу і закривається назад у коробці; наступний бар — зелений і закривається вище закриття бару-проколу → LONG за закриттям;
     Stop Loss = мінімум двох барів − 0,1 ATR; Take Profit = верх коробки; R:R ≥ 2, інакше пропуск; до N барів. Дзеркально — SHORT від верху («аптраст»).
  A2 «ВІДБІЙ ВІД МЕЖІ» без проколу: мінімум бару в межах 0,25 ATR від низу (не нижче), наступний бар зелений і вище — LONG; стоп і ціль як A1.
  A3 як A1, але з контекстом Вайкоффа: LONG лише якщо за 30 барів до початку коробки ціна була вище середини коробки на ≥ 3 ширини ATR («після зниження»), SHORT — дзеркально;
     і окремо протилежний контекст — щоб побачити різницю.
  КОНТРОЛЬ: такий самий вхід (бік, стоп у %, ціль у R) у випадковий бар тієї самої монети (зерно 5).
  «ПРАЦЮЄ» = плюс у кожному році 2021–2026 з n ≥ 30, t ≥ 2 і краще за контроль (t ≥ 2).
B. ЧИ ОЗНАКА СПРАВДІ ПОКАЗУЄ ЗМІНУ НАПРЯМКУ (доба, кожна монета і BTC): для події — зміна ціни через 10 і 30 днів у бік, який ознака обіцяє, проти середнього для
  всіх днів (той самий бік); частка днів, коли ціна через 30 днів пішла в обіцяний бік. Події (перший день, коли стало видно):
  B1 злам структури CHoCH: була висхідна структура (останній максимум і мінімум вищі за попередні; пивоти 3 дні з кожного боку) і закриття нижче останнього мінімуму → вниз; дзеркально → вгору.
  B2 ADX(14) піднявся вище 25 після ≥ 10 днів нижче 20 (вихід з боковику) — у бік +DI/−DI.
  B3 RSI(14) вийшов із зони: був > 70 і закрився < 70 → вниз; був < 30 і > 30 → вгору.
  B4 перетин MA50 і MA200 (золотий → вгору, мертвий → вниз).
  B5 індекс страху і жадібності: вийшов з «крайньої жадібності» (> 75 → ≤ 75) → вниз; з «крайнього страху» (< 25 → ≥ 25) → вгору (лише BTC, ETH, SOL, BNB, XRP — головні).
  B6 Choppiness(14) > 61,8 (боковик) → < 38,2 (тренд) за ≤ 10 днів — у бік руху за ці дні.
  «ПОКАЗУЄ» = краще за середнє в кожному році (n ≥ 30) і t ≥ 2.
C. ЯК ЦІ СТАНИ ВПЛИВАЮТЬ НА СВІНГ (swmfe_trades): стан на день входу — ADX < 20; Choppiness > 61,8; останній CHoCH проти угоди (≤ 30 днів); RSI добовий > 70 для LONG / < 30 для SHORT;
  страх і жадібність > 75 для LONG / < 25 для SHORT; funding за 7 днів у верхніх 10% для LONG / нижніх 10% для SHORT. $ на угоду в стані / поза ним, по роках.
  «ВАРТО ВРАХОВУВАТИ» = гірше в кожному році (n ≥ 50) і t ≤ −2; «ДОПОМАГАЄ» — краще так само.
Використання: range_flip_lab.py SW_TRADES FUNDING_DIR"""
import io, os, sys, json, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]); FD = sys.argv[2]; SYMS = sorted(SW.sym.unique()); FEE = 0.001; SL_ = 0.0005
pr = lambda *a: print(*a, flush=True)


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
    return None


def kl(j):
    s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"); out = []
    if raw:
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1h-{ym}.csv").decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out


jobs = []
for s in SYMS:
    d = dt.date(2020, 9, 1)
    while d <= dt.date(2026, 11, 1): jobs.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
K1 = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(3); jobs = []
    for s_ in SYMS:
        n_ = 24 * 365 * 5; t_ = 1600000000 + 3600 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.007, n_))); o_ = np.r_[c_[0], c_[:-1]]
        K1[s_] = list(zip(t_.tolist(), o_, np.maximum(o_, c_) * 1.002, np.minimum(o_, c_) * 0.998, c_))
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, jobs): K1.setdefault(s, []).extend(r)
def bars(s, per):
    a = pd.DataFrame(sorted(set(K1[s])), columns=["t", "o", "h", "l", "c"]); a["b"] = (a.t // per) * per
    g = a.groupby("b").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")).reset_index()
    return g[g.n >= (3 if per == 14400 else 20)].reset_index(drop=True)
def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; return pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(n).mean().to_numpy()
def walk(h, l, c, i0, n, side, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if side > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if side > 0 else (l[j] <= tp): return side * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return side * (c[j] - e) / risk, "time"
cost = lambda how, rp: (FEE + SL_ + (SL_ if how == "sl" else 0.0)) / rp


# ---------- A ----------
def study_a(s):
    if s not in K1 or not K1[s]: return []
    g = bars(s, 14400); t, o, h, l, c = (g[k].to_numpy(float) for k in ("b", "o", "h", "l", "c")); A = atr(h, l, c); n = len(c); rng = np.random.default_rng(5); out = []
    for N in (30, 60):
        busy = {}
        for i in range(N + 40, n - 2):
            a = A[i - 1]
            if not a > 0: continue
            top = h[i - N:i].max(); bot = l[i - N:i].min(); W = top - bot
            if not (3 * a <= W <= 12 * a): continue
            er = abs(c[i - 1] - c[i - N]) / max(1e-12, np.abs(np.diff(c[i - N:i])).sum())
            if er >= 0.3: continue
            def touches(x, lvl, up):
                idx = np.nonzero((x >= lvl - 0.25 * a) if up else (x <= lvl + 0.25 * a))[0]; k = 0; last = -99
                for q in idx:
                    if q - last >= 3: k += 1; last = q
                return k
            if touches(h[i - N:i], top, True) < 2 or touches(l[i - N:i], bot, False) < 2: continue
            mid = (top + bot) / 2; pre = c[i - N - 30] if i - N - 30 >= 0 else np.nan
            for side in (1, -1):
                ed = bot if side > 0 else top; opp = top if side > 0 else bot
                br = (l[i] < bot and c[i] > bot) if side > 0 else (h[i] > top and c[i] < top)
                bn = ((l[i] >= bot) and (l[i] <= bot + 0.25 * a)) if side > 0 else ((h[i] <= top) and (h[i] >= top - 0.25 * a))
                conf = (c[i + 1] > o[i + 1] and c[i + 1] > c[i]) if side > 0 else (c[i + 1] < o[i + 1] and c[i + 1] < c[i])
                if not conf: continue
                for kind, ok in (("A1", br), ("A2", bn)):
                    if not ok or i < busy.get((kind, side), 0): continue
                    e = c[i + 1]; sl = (min(l[i], l[i + 1]) - 0.1 * a) if side > 0 else (max(h[i], h[i + 1]) + 0.1 * a); risk = (e - sl) * side
                    if risk <= 0 or (opp - e) * side < 2 * risk: continue
                    rp = risk / e; R, how = walk(h, l, c, i + 2, N, side, e, sl, opp); u = 10 * (R - cost(how, rp))
                    k2 = int(rng.integers(100, n - N - 2)); e2 = c[k2]; rk = e2 * rp; Rc, hc = walk(h, l, c, k2 + 1, N, side, e2, e2 - side * rk, e2 + side * (opp - e) / risk * rk)
                    ctx = "—" if pre != pre else ("після зниження" if (pre - mid) >= 3 * a else ("після росту" if (mid - pre) >= 3 * a else "без явного руху"))
                    ctx_ok = (ctx == "після зниження") if side > 0 else (ctx == "після росту"); ctx_bad = (ctx == "після росту") if side > 0 else (ctx == "після зниження")
                    out.append((s, N, kind, side, pd.Timestamp(t[i + 1], unit="s").year, u, 10 * (Rc - cost(hc, rp)), how, "за Вайкоффом" if ctx_ok else ("проти Вайкоффа" if ctx_bad else "без контексту")))
                    busy[(kind, side)] = i + 2 + N // 2
    return out


with ThreadPoolExecutor(8) as ex: RA = [x for r in ex.map(study_a, SYMS) for x in r]
X = pd.DataFrame(RA, columns=["s", "N", "kind", "side", "y", "u", "uc", "how", "ctx"])
pr("ЧАСТИНА A. ТОРГІВЛЯ БОКОВИКА НА 4 ГОД (42 монети, 2021–2026). $ на угоду, ризик $10, витрати враховано. «навмання» — такий самий вхід у випадковий бар.")
found = []
def line(lab, z):
    global found
    if len(z) < 60: pr(f"  {lab:58s} n={len(z)} — замало"); return
    tt = z.u.mean() / (z.u.std() / np.sqrt(len(z))) if z.u.std() > 0 else 0; dd = z.u - z.uc; tc = dd.mean() / (dd.std() / np.sqrt(len(dd))) if dd.std() > 0 else 0
    ys = [y for y in range(2021, 2027) if (z.y == y).sum() >= 30]; by = [z[z.y == y].u.mean() for y in range(2021, 2027) if (z.y == y).sum() >= 30]
    ok = len(ys) >= 5 and tt >= 2 and tc >= 2 and all(b > 0 for b in by); found += [lab] if ok else []
    pr(f"  {lab:58s} n={len(z):5d} · ${z.u.mean():+.2f} (t={tt:+.1f}) · до цілі {100*(z.how=='tp').mean():3.0f}% · навмання ${z.uc.mean():+.2f} (різниця t={tc:+.1f}) · по роках "
       + " ".join(f"{y}:{z[z.y == y].u.mean():+.2f}({(z.y == y).sum()})" for y in range(2021, 2027) if (z.y == y).sum()) + ("   <<< ПРАЦЮЄ" if ok else ""))
for N in (30, 60):
    for kind, nm in (("A1", "пружина (хибний пробій межі + підтвердження)"), ("A2", "відбій від межі + підтвердження")):
        for sd, sn in ((1, "LONG від низу"), (-1, "SHORT від верху")):
            z = X[(X.N == N) & (X.kind == kind) & (X.side == sd)]; line(f"N={N} {nm} · {sn}", z)
            if kind == "A1":
                for cx in ("за Вайкоффом", "проти Вайкоффа"): line(f"      └ {cx}", z[z.ctx == cx])
pr("  ПРАЦЮЄ: " + ("; ".join(found) if found else "НІЧОГО"))

# ---------- B ----------
fng = {}
raw = get("https://api.alternative.me/fng/?limit=0&format=json")
try:
    for r in json.loads(raw)["data"]: fng[int(r["timestamp"]) // 86400] = int(r["value"])
except Exception: pass
pr(f"\nіндекс страху і жадібності: {len(fng)} днів")
D = {}
for s in SYMS:
    if s not in K1 or not K1[s]: continue
    g = bars(s, 86400); D[s] = g
def adx(h, l, c, n=14):
    up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]; pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = pd.Series(np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))).ewm(alpha=1 / n, adjust=False).mean()
    pdi = 100 * pd.Series(pdm).ewm(alpha=1 / n, adjust=False).mean() / tr; mdi = 100 * pd.Series(mdm).ewm(alpha=1 / n, adjust=False).mean() / tr
    dx = 100 * abs(pdi - mdi) / (pdi + mdi).replace(0, np.nan); return dx.ewm(alpha=1 / n, adjust=False).mean().to_numpy(), pdi.to_numpy(), mdi.to_numpy()
def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
def chop(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return (100 * np.log10(pd.Series(tr).rolling(n).sum() / (pd.Series(h).rolling(n).max() - pd.Series(l).rolling(n).min())) / np.log10(n)).to_numpy()
MAIN = {"BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"}; EV = []; ST = {}
for s, g in D.items():
    t = (g.b.to_numpy(float) // 86400).astype(int); h, l, c = (g[k].to_numpy(float) for k in ("h", "l", "c")); n = len(c)
    ax, pdi, mdi = adx(h, l, c); R = rsi(c); m50 = pd.Series(c).rolling(50).mean().to_numpy(); m200 = pd.Series(c).rolling(200).mean().to_numpy(); ch = chop(h, l, c)
    f10 = np.r_[c[10:] / c[:-10] - 1, np.full(10, np.nan)]; f30 = np.r_[c[30:] / c[:-30] - 1, np.full(30, np.nan)]
    # пивоти (видно через 3 дні) → структура і CHoCH
    K = 3; HH = []; LL = []; state = 0; last_choch = np.zeros(n); lc = 0; lcd = -999; pat = -1
    for i in range(n):
        q = i - K
        if q >= K:
            if h[q] == h[q - K:q + K + 1].max(): HH.append(h[q])
            if l[q] == l[q - K:q + K + 1].min(): LL.append(l[q])
        if len(HH) >= 2 and len(LL) >= 2:
            st = 1 if (HH[-1] > HH[-2] and LL[-1] > LL[-2]) else (-1 if (HH[-1] < HH[-2] and LL[-1] < LL[-2]) else 0)
            npv = len(HH) + len(LL)
            if state == 1 and c[i] < LL[-1]: EV.append((s, "B1 злам структури (CHoCH)", -1, t[i], f10[i], f30[i])); lc, lcd = -1, i; state = -1; pat = npv
            elif state == -1 and c[i] > HH[-1]: EV.append((s, "B1 злам структури (CHoCH)", 1, t[i], f10[i], f30[i])); lc, lcd = 1, i; state = 1; pat = npv
            elif st and npv > pat: state = st
        last_choch[i] = lc if i - lcd <= 30 else 0
    for i in range(30, n):
        if ax[i] > 25 and np.all(ax[i - 10:i] < 20): EV.append((s, "B2 вихід ADX з боковику", 1 if pdi[i] > mdi[i] else -1, t[i], f10[i], f30[i]))
        if R[i - 1] > 70 and R[i] < 70: EV.append((s, "B3 RSI вийшов із перекупленості", -1, t[i], f10[i], f30[i]))
        if R[i - 1] < 30 and R[i] > 30: EV.append((s, "B3 RSI вийшов із перепроданості", 1, t[i], f10[i], f30[i]))
        if m200[i - 1] == m200[i - 1] and (m50[i - 1] - m200[i - 1]) * (m50[i] - m200[i]) < 0: EV.append((s, "B4 перетин MA50/MA200", 1 if m50[i] > m200[i] else -1, t[i], f10[i], f30[i]))
        if np.nanmax(ch[i - 10:i]) > 61.8 and ch[i] < 38.2 and ch[i - 1] >= 38.2: EV.append((s, "B6 Choppiness: боковик → тренд", 1 if c[i] > c[i - 10] else -1, t[i], f10[i], f30[i]))
        if s in MAIN and (t[i] in fng) and (t[i] - 1 in fng):
            if fng[t[i] - 1] > 75 >= fng[t[i]]: EV.append((s, "B5 вихід із крайньої жадібності", -1, t[i], f10[i], f30[i]))
            if fng[t[i] - 1] < 25 <= fng[t[i]]: EV.append((s, "B5 вихід із крайнього страху", 1, t[i], f10[i], f30[i]))
    ST[s] = pd.DataFrame({"d": t, "adx": ax, "rsi": R, "chop": ch, "choch": last_choch, "f10": f10, "f30": f30})
E = pd.DataFrame(EV, columns=["s", "ev", "side", "d", "f10", "f30"]).dropna(); E["y"] = pd.to_datetime(E.d * 86400, unit="s").dt.year
BASE = pd.concat([v.assign(s=k) for k, v in ST.items()]).dropna(subset=["f30"]); BASE["y"] = pd.to_datetime(BASE.d * 86400, unit="s").dt.year
pr("\nЧАСТИНА B. ЧИ ОЗНАКА СПРАВДІ ПОКАЗУЄ, КУДИ ПІДЕ ЦІНА. Зміна ціни в ОБІЦЯНИЙ бік через 10 / 30 днів; «звичайно» — середнє для всіх днів у той самий бік.")
fb = []
for ev, z in E.groupby("ev"):
    for sd in (1, -1):
        q = z[z.side == sd]
        if len(q) < 30: continue
        g30 = sd * q.f30; b30 = sd * BASE.f30; tt = (g30.mean() - b30.mean()) / (g30.std() / np.sqrt(len(g30)))
        ys = [y for y in sorted(q.y.unique()) if (q.y == y).sum() >= 30]; by = [(sd * q[q.y == y].f30).mean() - (sd * BASE[BASE.y == y].f30).mean() for y in ys]
        ok = len(ys) >= 3 and tt >= 2 and all(b > 0 for b in by); fb += [f"{ev} {'↑' if sd > 0 else '↓'}"] if ok else []
        pr(f"  {ev:34s} {'вгору' if sd > 0 else 'вниз ':5s} подій {len(q):5d} · через 10 дн {100*(sd*q.f10).mean():+.1f}% (звичайно {100*(sd*BASE.f10).mean():+.1f}%) · через 30 дн {100*g30.mean():+.1f}% (звичайно {100*b30.mean():+.1f}%, t={tt:+.1f}) · "
           f"пішла в обіцяний бік {100*(g30 > 0).mean():.0f}% (звичайно {100*(b30 > 0).mean():.0f}%) · різниця по роках " + " ".join(f"{y}:{100*b:+.1f}" for y, b in zip(ys, by)) + ("   <<< ПОКАЗУЄ" if ok else ""))
pr("  ПОКАЗУЄ: " + ("; ".join(fb) if fb else "НІЧОГО"))

# ---------- C ----------
F = {}
for s in SYMS:
    p = f"{FD}/{s}.csv"
    if os.path.exists(p): d = pd.read_csv(p); F[s] = pd.Series(d.last_funding_rate.to_numpy(), index=(d.calc_time.to_numpy() // 1000 // 86400).astype(int)).groupby(level=0).sum().rolling(7).mean()
SW["d"] = ((SW.ts + 14400) // 86400).astype(int) - 1; rows = []
for r in SW.itertuples():
    st = ST.get(r.sym)
    if st is None: continue
    k = np.searchsorted(st.d.to_numpy(), r.d, side="right") - 1
    if k < 0: continue
    x = st.iloc[k]; f = F.get(r.sym); fv = float(f.get(r.d, np.nan)) if f is not None else np.nan; fg = fng.get(r.d)
    rows.append(dict(y=r.y, side=r.side, u=10 * (r.r - (SL_ + (SL_ if r.why == "SL" else 0)) / r.risk_pct), adx=x.adx, chop=x.chop, choch=x.choch, rsi=x.rsi, fng=fg, fund=fv))
C = pd.DataFrame(rows); q90 = C.fund.quantile(0.9); q10 = C.fund.quantile(0.1)
pr(f"\nЧАСТИНА C. СВІНГ ({len(C)} угод): $ на угоду, коли стан є / немає; по роках — різниця.")
CONDS = {"ADX < 20 (боковик)": C.adx < 20, "Choppiness > 61,8 (боковик)": C.chop > 61.8, "злам структури ПРОТИ угоди за 30 днів": C.choch * C.side < 0,
         "злам структури В БІК угоди за 30 днів": C.choch * C.side > 0, "RSI доби > 70 для LONG / < 30 для SHORT": ((C.side > 0) & (C.rsi > 70)) | ((C.side < 0) & (C.rsi < 30)),
         "крайня жадібність для LONG / страх для SHORT": ((C.side > 0) & (C.fng > 75)) | ((C.side < 0) & (C.fng < 25)),
         "крайній страх для LONG / жадібність для SHORT": ((C.side > 0) & (C.fng < 25)) | ((C.side < 0) & (C.fng > 75)),
         "funding дуже високий для LONG / дуже низький для SHORT": ((C.side > 0) & (C.fund > q90)) | ((C.side < 0) & (C.fund < q10))}
fc = []
for nm, m in CONDS.items():
    a, b = C[m], C[~m]
    if len(a) < 100: pr(f"  {nm:52s} n={len(a)} — замало"); continue
    tt = (a.u.mean() - b.u.mean()) / np.sqrt(a.u.var() / len(a) + b.u.var() / len(b)); ys = [y for y in sorted(a.y.unique()) if (a.y == y).sum() >= 50]
    by = [a[a.y == y].u.mean() - b[b.y == y].u.mean() for y in ys]; bad = len(ys) >= 4 and tt <= -2 and all(x < 0 for x in by); good = len(ys) >= 4 and tt >= 2 and all(x > 0 for x in by)
    fc += [f"{nm} ({'гірше' if bad else 'краще'})"] if bad or good else []
    pr(f"  {nm:52s} n={len(a):5d} · ${a.u.mean():+.2f} проти ${b.u.mean():+.2f} (t={tt:+.1f}) · різниця по роках " + " ".join(f"{y}:{x:+.2f}" for y, x in zip(ys, by)) + ("   <<< ВАРТО ВРАХОВУВАТИ" if bad else ("   <<< ДОПОМАГАЄ" if good else "")))
pr("  ВАРТО ВРАХОВУВАТИ / ДОПОМАГАЄ: " + ("; ".join(fc) if fc else "НІЧОГО"))
