"""READ-ONLY. СВІНГ НА НЕ-КРИПТО: сільськогосподарські ф'ючерси (соєва олія тощо), метали, енергія, індекси + усе не-крипто, що є на Binance USDT-M (02.12.2026,
питання власниці: «аналітик торгує соєвою олією — там менше маніпуляцій, краще працюють рівні; що ще можна торгувати на ф'ючерсах?»). Записано ДО запуску. ГІПОТЕЗА.
ЧАСТИНА A. Список не-крипто ф'ючерсів Binance USDT-M (fapi/v1/exchangeInfo: underlyingType ≠ COIN, статус TRADING) — що власниця реально може торгувати.
ЧАСТИНА B. Правила СВІНГ БЕЗ ЗМІН (як signal_life_lab.sw_signals): 4-годинні свічки з годинних; тренд — MA200; вхід — пробій 20-барного максимуму/мінімуму
  або повернення (RSI2 < 10 / > 90, Боллінджер 2σ) за трендом; Stop Loss 3 ATR(14), Take Profit 18 ATR (6R), до 60 чотиригодинних барів; одна позиція на інструмент;
  стоп першим у спірному барі; ризик $10, комісія 0,10%.
  ДЖЕРЕЛА: Yahoo (годинні за ≈730 днів): аграрні ZL=F соєва олія, ZS=F соя, ZM=F соєвий шрот, ZC=F кукурудза, ZW=F пшениця, KE=F пшениця KC, KC=F кава, CC=F какао,
    SB=F цукор, CT=F бавовна, LE=F жива худоба, HE=F свинина, OJ=F апельсиновий сік; метали GC=F, SI=F, HG=F мідь, PL=F платина, PA=F паладій; енергія CL=F, NG=F, HO=F, RB=F;
    індекси ES=F, NQ=F, YM=F; для порівняння — BTC-USD, ETH-USD, SOL-USD з того самого Yahoo за той самий період.
    Binance: годинні свічки кожного не-крипто ф'ючерса з частини A від лістингу.
«ПІДХОДИТЬ» = група (і окремо інструмент) у плюсі в КОЖНОМУ з двох років вибірки Yahoo (≈ 12.2024–11.2025 і 12.2025–11.2026) при n ≥ 30 у групі на рік;
  для інструмента — n ≥ 15 на рік. Висновок лише як кандидат у тихий запис (наживо — спершу спостереження).
Використання: agri_lab.py OUT.txt"""
import io, json, sys, zipfile, urllib.request, urllib.error, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
OUT = sys.argv[1]; FEE = 0.001; lines = []
pr = lambda x="": (print(x, flush=True), lines.append(str(x)))
YF = {"аграрні": "ZL=F ZS=F ZM=F ZC=F ZW=F KE=F KC=F CC=F SB=F CT=F LE=F HE=F OJ=F", "метали": "GC=F SI=F HG=F PL=F PA=F", "енергія": "CL=F NG=F HO=F RB=F",
      "індекси": "ES=F NQ=F YM=F", "крипто (для порівняння)": "BTC-USD ETH-USD SOL-USD"}
NM = {"ZL=F": "соєва олія", "ZS=F": "соя", "ZM=F": "соєвий шрот", "ZC=F": "кукурудза", "ZW=F": "пшениця", "KE=F": "пшениця KC", "KC=F": "кава", "CC=F": "какао", "SB=F": "цукор",
      "CT=F": "бавовна", "LE=F": "жива худоба", "HE=F": "свинина", "OJ=F": "апельсиновий сік", "GC=F": "золото", "SI=F": "срібло", "HG=F": "мідь", "PL=F": "платина", "PA=F": "паладій",
      "CL=F": "нафта WTI", "NG=F": "газ", "HO=F": "дизель", "RB=F": "бензин", "ES=F": "S&P 500", "NQ=F": "Nasdaq 100", "YM=F": "Dow Jones", "BTC-USD": "біткоїн", "ETH-USD": "ефір", "SOL-USD": "SOL"}


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
    return None


# ---------- A. не-крипто на Binance ----------
bn = []
raw = get("https://fapi.binance.com/fapi/v1/exchangeInfo")
if raw:
    for s in json.loads(raw).get("symbols", []):
        if s.get("quoteAsset") == "USDT" and s.get("status") == "TRADING" and str(s.get("underlyingType", "COIN")).upper() != "COIN":
            bn.append((s["symbol"], s.get("underlyingType"), ",".join(s.get("underlyingSubType") or []), dt.datetime.utcfromtimestamp(int(s.get("onboardDate", 0)) / 1000).strftime("%d.%m.%Y")))
pr(f"A. Не-крипто ф'ючерси на Binance USDT-M зараз: {len(bn)}" if raw else "A. exchangeInfo Binance недоступний")
for s, u, sub, d in sorted(bn, key=lambda x: (x[1] or "", x[0])): pr(f"  {s:14s} {u or '':10s} {sub:20s} з {d}")


# ---------- B. СВІНГ ----------
def h4_from_1h(t, o, h, l, c):
    d = pd.DataFrame({"t": t, "o": o, "h": h, "l": l, "c": c}); d["b"] = (d.t // 14400) * 14400
    g = d.groupby("b").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")).reset_index()
    g = g[g.n >= 2]
    return g.b.to_numpy(float), g.h.to_numpy(float), g.l.to_numpy(float), g.c.to_numpy(float)


def rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()


def ev(x):
    x = np.nan_to_num(x.astype(float)) > 0; return x & ~np.r_[False, x[:-1]]


def swing(t, h, l, c):
    S = pd.Series; m200 = S(c).rolling(200).mean().to_numpy(); up, dn = c > m200, c < m200
    hi20 = S(h).rolling(20).max().shift(1).to_numpy(); lo20 = S(l).rolling(20).min().shift(1).to_numpy(); r2 = rsi(c, 2); mb = S(c).rolling(20).mean().to_numpy(); sb = S(c).rolling(20).std().to_numpy()
    L_ = ev(c > hi20) & up | ev((r2 < 10) & up) | ev((c < mb - 2 * sb) & up); S_ = ev(c < lo20) & dn | ev((r2 > 90) & dn) | ev((c > mb + 2 * sb) & dn)
    pc = np.r_[c[0], c[:-1]]; A = S(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    out = []; busy = -1
    for i in range(230, len(c) - 1):
        if i <= busy or not A[i] > 0: continue
        sd = 1 if L_[i] else (-1 if S_[i] else 0)
        if not sd: continue
        e = c[i]; sl = e - sd * 3 * A[i]; tp = e + sd * 18 * A[i]; risk = 3 * A[i]; R = None; j = i
        for j in range(i + 1, min(len(c), i + 61)):
            if (l[j] <= sl) if sd > 0 else (h[j] >= sl): R = -1.0; break
            if (h[j] >= tp) if sd > 0 else (l[j] <= tp): R = 6.0; break
        if R is None: R = sd * (c[j] - e) / risk
        busy = j; out.append((t[i], 10 * (R - FEE * e / risk)))
    return out


def yf(tk):
    raw = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?interval=1h&range=730d")
    try:
        r = json.loads(raw)["chart"]["result"][0]; q = r["indicators"]["quote"][0]
        d = pd.DataFrame({"t": r["timestamp"], "o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"]}).dropna()
        return d.t.to_numpy(float), d.o.to_numpy(float), d.h.to_numpy(float), d.l.to_numpy(float), d.c.to_numpy(float)
    except Exception: return None


def bnk(sym):
    rows = []; d = dt.date(2025, 1, 1)
    jobs = []
    while d < dt.date(2026, 12, 1): jobs.append(f"https://data.binance.vision/data/futures/um/monthly/klines/{sym}/1h/{sym}-1h-{d.strftime('%Y-%m')}.zip"); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    for u in jobs:
        raw = get(u)
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for ln in z.read(z.namelist()[0]).decode().splitlines():
                p = ln.split(",")
                try: rows.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4])))
                except Exception: pass
    if len(rows) < 1500: return None
    a = np.array(sorted(set(rows)), dtype=float); return a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4]


def run_one(src):
    kind, tk = src; d = yf(tk) if kind == "yf" else bnk(tk)
    if d is None: return tk, None
    return tk, swing(*h4_from_1h(*d))


now = time.time(); Y1 = now - 365 * 86400
def table(title, res, names):
    pr(f"\n{title}  ($ на угоду · угод · рік 1 / рік 2 — $ на угоду і кількість)")
    tot = []
    for tk in names:
        tr = res.get(tk)
        if tr is None: pr(f"  {NM.get(tk, tk):18s} даних немає"); continue
        if not tr: pr(f"  {NM.get(tk, tk):18s} сигналів немає"); continue
        u = np.array([x[1] for x in tr]); ts = np.array([x[0] for x in tr]); a, b = u[ts < Y1], u[ts >= Y1]; tot.append((ts, u))
        ok = len(a) >= 15 and len(b) >= 15 and a.mean() > 0 and b.mean() > 0
        pr(f"  {NM.get(tk, tk):18s} {u.mean():+6.2f} · {len(u):3d} · разом {u.sum():+6.0f} $ · рік 1 {a.mean() if len(a) else float('nan'):+.2f} ({len(a)}) / рік 2 {b.mean() if len(b) else float('nan'):+.2f} ({len(b)})" + ("   <<< ПІДХОДИТЬ" if ok else ""))
    if tot:
        ts = np.concatenate([x[0] for x in tot]); u = np.concatenate([x[1] for x in tot]); a, b = u[ts < Y1], u[ts >= Y1]
        ok = len(a) >= 30 and len(b) >= 30 and a.mean() > 0 and b.mean() > 0
        pr(f"  ГРУПА: {u.mean():+.2f} на угоду · {len(u)} угод · разом {u.sum():+.0f} $ · рік 1 {a.mean() if len(a) else float('nan'):+.2f} ({len(a)}) / рік 2 {b.mean() if len(b) else float('nan'):+.2f} ({len(b)})" + ("   <<< ГРУПА ПІДХОДИТЬ" if ok else ""))


srcs = [("yf", tk) for g in YF.values() for tk in g.split()] + [("bn", s) for s, *_ in bn]
with ThreadPoolExecutor(8) as ex: R = dict(ex.map(run_one, srcs))
pr("\nB. СВІНГ (правила без змін) на 4-годинних свічках, ризик $10, комісія 0,10%. Рік 1 — старші 12 місяців, рік 2 — останні 12 місяців.")
for g, s in YF.items(): table(f"Yahoo · {g}", R, s.split())
if bn: table("Binance · не-крипто ф'ючерси (історія від лістингу)", R, [s for s, *_ in bn])
open(OUT, "w").write("\n".join(lines) + "\n")
