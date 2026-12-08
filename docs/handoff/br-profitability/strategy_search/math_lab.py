"""READ-ONLY. МАТЕМАТИЧНІ СТРАТЕГІЇ НА ВСІХ Ф'ЮЧЕРСАХ (08.12.2026, власниця: «шукай алгоритми, закономірності, рівняння»). Раніше: ТОП-МОНЕТИ ДНЯ (пампи/дампи) НА ВСІХ USDT-Ф'ЮЧЕРСАХ BINANCE (07.12.2026, власниця: «перевір на всіх монетах»). Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА.
Денні свічки data.binance.vision 2022–2026. Використання: movers_all_lab.py swmfe_trades.csv"""
import io, os, re, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
OLD = set(pd.read_csv(sys.argv[1]).sym); pr = lambda *a: print(*a, flush=True)
FEE, SLP = 0.001, 0.0005
TRADFI = {"XAUUSDT", "XAGUSDT", "XPTUSDT", "XPDUSDT", "CLUSDT", "BZUSDT", "NATGASUSDT", "COPPERUSDT", "NVDAUSDT", "TSLAUSDT", "AAPLUSDT", "MSFTUSDT", "AMZNUSDT", "GOOGLUSDT", "METAUSDT",
          "MSTRUSDT", "COINUSDT", "HOODUSDT", "NFLXUSDT", "BABAUSDT", "SPCXUSDT", "PLTRUSDT", "AMDUSDT", "INTCUSDT", "QQQUSDT", "SPYUSDT", "CRCLUSDT", "PAXGUSDT", "XAUTUSDT"}
def get(url, tries=5):
    for k in range(tries):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
def listing(prefix):
    out, marker = [], ""
    while True:
        raw = get(f"https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix={prefix}&marker={marker}")
        if not raw: break
        t = raw.decode(); ps = re.findall(r"<Prefix>([^<]+)</Prefix>", t)[1:] + re.findall(r"<Key>([^<]+)</Key>", t); out += ps
        if "<IsTruncated>true</IsTruncated>" not in t or not ps: break
        marker = ps[-1]
    return out
if os.environ.get("RF_FAKE"):
    SY = sorted(OLD)[:6] + ["AAAUSDT", "BBBUSDT", "XAUUSDT"]
else:
    SY = sorted({p.rstrip("/").split("/")[-1] for p in listing("data/futures/um/monthly/klines/")})
    SY = [s for s in SY if s.endswith("USDT") and "_" not in s]
pr(f"символів USDT-ф'ючерсів: {len(SY)}")
if len(SY) < 50 and not os.environ.get("RF_FAKE"): pr("СПИСОК СИМВОЛІВ НЕ ОТРИМАНО — зупинка"); sys.exit(1)

def months(s):
    ks = listing(f"data/futures/um/monthly/klines/{s}/1d/")
    ms = sorted({m.group(1) for k in ks for m in [re.search(r"-1d-(\d{4}-\d{2})\.zip$", k)] if m})
    return [m for m in ms if "2021-12" <= m <= "2026-11"]
def load(s):
    if os.environ.get("RF_FAKE"):
        rg = np.random.default_rng(abs(hash(s)) % 1000); n_ = 365 * 4; t_ = 1640995200 + 86400 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.05, n_)))
        return s, pd.DataFrame({"t": t_, "o": np.r_[c_[0], c_[:-1]], "h": c_ * 1.03, "l": c_ * 0.97, "c": c_, "qv": 5e7})
    rows = []
    for ym in months(s):
        raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1d/{s}-1d-{ym}.zip")
        if not raw: continue
        try:
            for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1d-{ym}.csv").decode().splitlines():
                p = ln.split(",")
                try: rows.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[7])))
                except Exception: pass
        except Exception: pass
    if not rows: return s, None
    d = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "qv"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    return s, d
with ThreadPoolExecutor(24) as ex: DATA = {s: d for s, d in ex.map(load, [x for x in SY if x not in TRADFI]) if d is not None and len(d) >= 120}
pr(f"завантажено денних: {len(DATA)} монет")

# Записано ДО запуску. ЗОВНІШНЄ (академічні/хедж-фонд підходи), ГІПОТЕЗА. Рахунок $4 000, без плеча (сума позицій ≤ $4 000), комісія+прослизання 0,15% за кожну зміну позиції.
# Монети: обіг ≥ $20 млн за день, ≥ 120 днів історії. Показуємо $ за рік на $4 000, найбільше падіння, частку днів/тижнів у плюсі; 2022–24 / 2025–26 окремо.
#  A «Імпульс тижнями» (Liu & Tsyvinski): щонеділі купуємо 10 монет з найбільшим ростом за 4 тижні, продаємо 10 найслабших; тримаємо тиждень.
#  A2 те саме, лише LONG-сторона (10 найсильніших), і лише коли BTC над MA200.
#  B «Відхилення від біткоїна» (стат-арбітраж): щодня рахуємо, наскільки монета за добу відхилилась від того, що «належало» за рухом BTC (бета за 60 днів);
#    купуємо 10 найбільш «недооцінених», продаємо 10 «переоцінених», тримаємо 1 день (і варіант 3 дні).
#  C «Пробій волатильності» (Ларрі Вільямс) на BTC, ETH, SOL, BNB, XRP: LONG, якщо ціна за день піднялась вище відкриття + 0,5 × діапазон учора; вихід на закритті. Дзеркально SHORT.
#  D «Тренд з цільовою волатильністю»: 20 найбільших монет, LONG коли ціна над MA50 і MA50 росте (SHORT дзеркально), розмір так, щоб кожна позиція мала однакову волатильність.
CAP = 4000.0; FEEX = 0.0015
px = pd.DataFrame({s: pd.Series(d.c.values, index=(d.t // 86400).astype(int)) for s, d in DATA.items()}).sort_index()
op = pd.DataFrame({s: pd.Series(d.o.values, index=(d.t // 86400).astype(int)) for s, d in DATA.items()}).reindex(px.index)
hi = pd.DataFrame({s: pd.Series(d.h.values, index=(d.t // 86400).astype(int)) for s, d in DATA.items()}).reindex(px.index)
lo = pd.DataFrame({s: pd.Series(d.l.values, index=(d.t // 86400).astype(int)) for s, d in DATA.items()}).reindex(px.index)
qv = pd.DataFrame({s: pd.Series(d.qv.values, index=(d.t // 86400).astype(int)) for s, d in DATA.items()}).reindex(px.index)
ret = px.pct_change(); age = px.notna().cumsum()
ok = (qv.rolling(7).mean() >= 2e7) & (age >= 120)
B_ = px.get("BTCUSDT"); bull = (B_ > B_.rolling(200, min_periods=150).mean()) if B_ is not None else pd.Series(True, index=px.index)
def report(nm, pnl, unit="день"):
    pnl = pnl.dropna()
    if not len(pnl): pr(f"  {nm}: даних немає"); return
    yr = pd.to_datetime(pnl.index * 86400, unit="s").year; eq = pnl.cumsum(); dd = (eq - eq.cummax()).min()
    by = pnl.groupby(yr).sum()
    e_, l_ = pnl[yr <= 2024].sum() / max(1, len(set(yr[yr <= 2024]))), pnl[yr >= 2025].sum() / max(1, len(set(yr[yr >= 2025])))
    pr(f"  {nm}: разом ${pnl.sum():+,.0f} · найбільше падіння ${dd:,.0f} · {unit} у плюсі {100*(pnl > 0).mean():.0f}% · середньо за рік 2022–24 ${e_:+,.0f} / 2025–26 ${l_:+,.0f}".replace(",", " "))
    pr("     по роках: " + " · ".join(f"{y}: ${v:+,.0f}".replace(",", " ") for y, v in by.items()))
pr("\n=== МАТЕМАТИЧНІ СТРАТЕГІЇ (рахунок $4 000, без плеча) ===")
# A — тижневий імпульс
days = px.index.to_numpy(); sundays = [d for d in days if pd.Timestamp(int(d) * 86400, unit="s").day_of_week == 6]
def mom(longonly=False, bullonly=False, n=10, look=28, rev=False):
    out = {}; prev = set()
    for k in range(len(sundays) - 1):
        d0, d1 = sundays[k], sundays[k + 1]
        if d0 - look not in px.index: continue
        r = (px.loc[d0] / px.loc[d0 - look] - 1)[ok.loc[d0]].dropna()
        if len(r) < 40: continue
        L_ = list(r.nlargest(n).index); S_ = [] if longonly else list(r.nsmallest(n).index)
        if rev: L_, S_ = S_, L_
        if bullonly and not bool(bull.get(d0, False)): L_, S_ = [], []
        legs = len(L_) + len(S_)
        if not legs: out[d1] = 0.0; prev = set(); continue
        w = CAP / legs; g = (px.loc[d1] / px.loc[d0] - 1)
        p = sum(w * g.get(s, 0) for s in L_) - sum(w * g.get(s, 0) for s in S_)
        cur = set(L_) | {"-" + s for s in S_}; turn = len(cur ^ prev) / max(1, legs); prev = cur
        out[d1] = p - CAP * FEEX * min(2.0, turn)
    return pd.Series(out)
report("A  імпульс 4 тижні: 10 LONG + 10 SHORT, щотижня", mom(), "тиждень")
report("A2 імпульс 4 тижні: лише 10 LONG, лише коли BTC над MA200", mom(longonly=True, bullonly=True), "тиждень")
report("A3 ЗВОРОТНИЙ: купити 10 найслабших за тиждень, продати 10 найсильніших", mom(look=7, rev=True), "тиждень")
# B — відхилення від BTC
if B_ is not None:
    rb = ret["BTCUSDT"]; beta = ret.rolling(60).cov(rb).div(rb.rolling(60).var(), axis=0)
    resid = ret.sub(beta.mul(rb, axis=0))
    def statarb(hold=1, n=10):
        out = {}
        for i in range(61, len(days) - hold):
            d0 = days[i]; rr = resid.loc[d0][ok.loc[d0]].dropna()
            if len(rr) < 40: continue
            L_ = rr.nsmallest(n).index; S_ = rr.nlargest(n).index; w = CAP / (2 * n)
            g = px.loc[days[i + hold]] / px.loc[d0] - 1; gb = px.loc[days[i + hold], "BTCUSDT"] / px.loc[d0, "BTCUSDT"] - 1
            p = sum(w * (g.get(s, 0) - beta.loc[d0].get(s, 1) * gb) for s in L_) - sum(w * (g.get(s, 0) - beta.loc[d0].get(s, 1) * gb) for s in S_)
            out[days[i + hold]] = p / hold - CAP * FEEX * 2 / hold
        return pd.Series(out)
    report("B  відхилення від BTC, 10+10, тримати 1 день", statarb(1))
    report("B2 відхилення від BTC, 10+10, тримати 3 дні", statarb(3))
# C — пробій волатильності
for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"):
    if s not in px.columns: continue
    rng = (hi[s] - lo[s]).shift(1); trigL = op[s] + 0.5 * rng; trigS = op[s] - 0.5 * rng
    pL = ((px[s] - trigL) / trigL).where(hi[s] >= trigL); pS = ((trigS - px[s]) / trigS).where(lo[s] <= trigS)
    both = pL.fillna(0) + pS.fillna(0); n_ = pL.notna().astype(int) + pS.notna().astype(int)
    report(f"C  пробій волатильності {s.replace('USDT','')} (вся сума в угоду)", (CAP * (both - FEEX * 2 * n_)).where(n_ > 0))
# D — тренд з цільовою волатильністю
top = qv.rolling(30).mean().iloc[-400:].mean().nlargest(25).index
m50 = px[top].rolling(50).mean(); sig = np.sign((px[top] > m50).astype(int) - (px[top] < m50).astype(int)) * ((m50.diff(5) * np.sign(px[top] - m50)) > 0)
vol = ret[top].rolling(30).std(); wv = (0.02 / vol).clip(upper=3.0); wv = wv.div(wv.where(sig != 0).sum(axis=1).clip(lower=1e-9), axis=0) * CAP
pos = (sig * wv).shift(1); pnlD = (pos * ret[top]).sum(axis=1) - FEEX * pos.diff().abs().sum(axis=1)
report("D  тренд MA50 з однаковою волатильністю (25 найбільших монет)", pnlD.iloc[220:])
