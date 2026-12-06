"""READ-ONLY. ЯК ЗАРОБЛЯТИ, КОЛИ БІТКОЇН ІДЕ БОКОМ (06.12.2026, власниця: «у боковику теж хтось заробляє — знайди ключ; фонди, теханаліз, менший таймфрейм»). Записано ДО запуску. ГІПОТЕЗИ; ідеї — ЗОВНІШНЄ.
42 монети СВІНГу, 2022–2026. БОКОВИК = правило Офісу btc_flat30 на вчорашньому закритті. Усе рахуємо окремо «BTC боком» і «BTC не боком», по роках, 2022–24 / 2025–26.
A «СИЛЬНІ ПРОТИ СЛАБКИХ» (моментум між монетами, ринково-нейтрально; Liu–Tsyvinski–Wu): щопонеділка купити 5 монет із найбільшим ростом за 14 днів і продати 5 з найменшим, по $400 на монету, тримати 7 днів.
B «ВІДКАТ ДО СЕРЕДНЬОГО» (стат-арбітраж, «найслабші відновлюються»): кожні 3 дні купити 5 найслабших за 3 дні і продати 5 найсильніших, по $400, тримати 3 дні.
C «СТИСК → ВИХІД» (Bollinger squeeze): ширина смуг (20 днів) у найнижчих 10% за 180 днів → протягом 10 днів перше закриття за межею 20 днів → угода в бік виходу;
   стоп — середина діапазону, ціль — висота діапазону від входу, до 20 днів; ризик $10.
D «МЕНШИЙ ТАЙМФРЕЙМ: ВІДКАТ НА ГОДИННИКУ»: монета тиха (ADX(14) на 4 год < 20); годинний RSI(2) < 5 → LONG, > 95 → SHORT; ціль — середня 20 годин, стоп 2 ATR(1 год), до 24 год; ризик $10;
   не частіше раз на 12 год на монету.
E «СТАВКА ФІНАНСУВАННЯ» (що роблять фонди: купити на споті + продати ф'ючерс = без ризику ціни): щопонеділка 5 монет з найбільшою середньою ставкою за 7 днів, по $400 на монету,
   заробіток = сума ставок за наступні 7 днів; витрати 0,4% обороту на тиждень (купити/продати обидві ноги).
Витрати угод A–D: 0,10% + 0,05% на вхід/вихід. Показуємо долари при капіталі $4 000.
Використання: sideways_lab.py swmfe_trades.csv FUNDING_DIR"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]).sort_values("ts"); pr = lambda *a: print(*a, flush=True)
FEE, SLP, TPR, HOLD = 0.001, 0.0005, 6.0, 60; SYMS = sorted(set(SW.sym))


def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
def kl(j):
    s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"); out = []
    if raw:
        for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1h-{ym}.csv").decode().splitlines():
            p = ln.split(",")
            try: out.append((int(p[0]) // 1000, float(p[2]), float(p[3]), float(p[4])))
            except Exception: pass
    return s, out
jobs = []
for s in SYMS:
    d = dt.date(2021, 12, 1)
    while d <= dt.date(2026, 11, 1): jobs.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
H1 = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(1); jobs = []
    for s_ in SYMS:
        n_ = 24 * 365 * 5; t_ = 1638316800 + 3600 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.007, n_))); H1[s_] = list(zip(t_, c_ * 1.003, c_ * 0.997, c_))
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, jobs): H1.setdefault(s, []).extend(r)
B4 = {}
for s, v in H1.items():
    if not v: continue
    g = pd.DataFrame(sorted(set(v)), columns=["t", "h", "l", "c"]); g["b"] = (g.t // 14400) * 14400
    a = g.groupby("b").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(); B4[s] = (a.b.to_numpy(float), a.h.to_numpy(), a.l.to_numpy(), a.c.to_numpy())
pr(f"4-год свічки: {len(B4)} монет")
_bt, _bh, _bl, _bc = B4["BTCUSDT"]; _dd = pd.Series(_bc, index=(_bt // 86400).astype(int)).groupby(level=0).last(); _sma = _dd.rolling(200, min_periods=150).mean()
_reg = (_dd > _sma).astype(int) - (_dd <= _sma).astype(int); _reg[_sma.isna()] = 0
def regime(ts):
    d = int(ts // 86400) - 1; k = _reg.index.searchsorted(d, side="right") - 1
    return int(_reg.iloc[k]) if k >= 0 else 0
P3 = []; P4 = []
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp


def walk(h, l, c, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return sd * (c[j] - e) / risk, "time"

FD = sys.argv[2]
def rsi_(c, n):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.where(d > 0, d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.where(d < 0, -d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
DC = {}
for s in B4:
    t4, H, L, C = B4[s]; d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": H, "l": L, "c": C}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")); DC[s] = d
CL = pd.DataFrame({s: d.c for s, d in DC.items()}).sort_index(); BTC = CL["BTCUSDT"] if "BTCUSDT" in CL else CL.iloc[:, 0]
def flat(d):
    k = BTC.index.searchsorted(d, side="right") - 1
    if k < 31: return None
    c = BTC.iloc[k - 30:k + 1].to_numpy(); ch = c[-1] / c[0] - 1; path = np.abs(np.diff(np.log(c))).sum()
    return bool(abs(ch) < 0.08 or (path > 0 and abs(np.log(c[-1] / c[0])) / path < 0.15))
yr = lambda d: pd.Timestamp(int(d) * 86400, unit="s").year
FEE2 = 2 * (FEE + SLP)
def summ(nm, rows):
    X = pd.DataFrame(rows, columns=["d", "u", "fl"])
    if not len(X): pr(f"  {nm}: немає угод"); return
    for lab, z in (("BTC БОКОМ", X[X.fl == True]), ("BTC НЕ боком", X[X.fl == False])):
        if not len(z): continue
        e = z.sort_values("d").u.cumsum().to_numpy(); dd = (e - np.maximum.accumulate(e)).min(); ys = z.groupby(z.d.map(yr)).u.sum()
        a, b = z[z.d.map(yr) <= 2024].u.sum(), z[z.d.map(yr) >= 2025].u.sum()
        pr(f"  {nm} · {lab}: {len(z)} · ${z.u.mean():+.2f} на раз · у плюсі {100*(z.u > 0).mean():.0f}% · разом ${z.u.sum():+,.0f} · падіння ${dd:,.0f} · 2022–24 ${a:+,.0f} / 2025–26 ${b:+,.0f} · ".replace(",", " ")
           + " ".join(f"{y}:{v:+.0f}" for y, v in ys.items()))
days = CL.index[(CL.index >= int(pd.Timestamp("2022-02-01").timestamp() // 86400))]
# A і B
for nm, look, hold, mode in (("A сильні проти слабких (14 дн, 7 дн)", 14, 7, "mom"), ("B відкат до середнього (3 дн, 3 дн)", 3, 3, "rev")):
    rows = []; d = days[0]
    while d + hold <= days[-1]:
        if nm.startswith("A") and pd.Timestamp(int(d) * 86400, unit="s").day_of_week != 0: d += 1; continue
        r0 = CL.loc[d] / CL.loc[d - look] - 1 if (d - look) in CL.index else None
        if r0 is not None and d + hold in CL.index:
            r0 = r0.dropna(); r0 = r0[r0.index != "BTCUSDT"]
            if len(r0) >= 20:
                top, bot = r0.nlargest(5).index, r0.nsmallest(5).index; fw = CL.loc[d + hold] / CL.loc[d] - 1
                L_, S_ = (top, bot) if mode == "mom" else (bot, top)
                pnl = 400 * (fw[L_].sum() - fw[S_].sum()) - 400 * 10 * FEE2
                if np.isfinite(pnl): rows.append((d, pnl, flat(d)))
        d += hold if nm.startswith("B") else 1
    summ(nm, rows)
# C стиск → вихід
rows = []
for s, dd_ in DC.items():
    if s == "BTCUSDT": continue
    t4, H4, L4, C4 = B4[s]; c = dd_.c.to_numpy(); h = dd_.h.to_numpy(); l = dd_.l.to_numpy(); ix = dd_.index.to_numpy()
    mb = pd.Series(c).rolling(20).mean(); sb = pd.Series(c).rolling(20).std(); bw = (4 * sb / mb).to_numpy(); q10 = pd.Series(bw).rolling(180, min_periods=120).quantile(0.10).to_numpy()
    hi20 = pd.Series(h).rolling(20).max().shift(1).to_numpy(); lo20 = pd.Series(l).rolling(20).min().shift(1).to_numpy(); last = -99
    for k in range(200, len(c) - 2):
        if not (bw[k] <= q10[k]) or k <= last: continue
        for q in range(k + 1, min(len(c) - 1, k + 11)):
            sd = 1 if c[q] > hi20[q] else (-1 if c[q] < lo20[q] else 0)
            if not sd: continue
            e = c[q]; mid = (hi20[q] + lo20[q]) / 2; rng = hi20[q] - lo20[q]; slv = mid; tpv = e + sd * rng; rp = abs(e - slv) / e
            if rp < 0.003 or sd * (e - slv) <= 0: break
            j0 = int(np.searchsorted(t4, (int(ix[q]) + 1) * 86400)); Rv, how = walk(H4, L4, C4, j0, 120, sd, e, slv, tpv)
            rows.append((int(ix[q]), 10 * (Rv - cost(how, rp)), flat(int(ix[q])))); last = q + 10; break
summ("C стиск → вихід", rows)
# D годинний відкат у тихій монеті
rows = []
for s in DC:
    if s == "BTCUSDT" or s not in H1: continue
    a = np.array(sorted(set(H1[s]))); t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; r2 = rsi_(c, 2); ma = pd.Series(c).rolling(20).mean().to_numpy()
    pc = np.r_[c[0], c[:-1]]; atr = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy()
    t4, H4, L4, C4 = B4[s]; p4 = np.r_[C4[0], C4[:-1]]; tr4 = np.maximum(H4 - L4, np.maximum(abs(H4 - p4), abs(L4 - p4)))
    up = np.maximum(H4 - np.r_[H4[0], H4[:-1]], 0); dn = np.maximum(np.r_[L4[0], L4[:-1]] - L4, 0); pdm = np.where(up > dn, up, 0); mdm = np.where(dn > up, dn, 0)
    at4 = pd.Series(tr4).ewm(alpha=1 / 14, adjust=False).mean(); pdi = 100 * pd.Series(pdm).ewm(alpha=1 / 14, adjust=False).mean() / at4; mdi = 100 * pd.Series(mdm).ewm(alpha=1 / 14, adjust=False).mean() / at4
    adx = (100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(); last = 0
    for i in range(200, len(c) - 25):
        if t[i] < last + 12 * 3600 or not np.isfinite(atr[i]) or not np.isfinite(ma[i]): continue
        sd = 1 if r2[i] < 5 else (-1 if r2[i] > 95 else 0)
        if not sd: continue
        k4 = int(np.searchsorted(t4, t[i] - 14400, side="right")) - 1
        if k4 < 30 or not (adx[k4] < 20): continue
        e = c[i]; slv = e - sd * 2 * atr[i]; tpv = ma[i]; rp = abs(e - slv) / e
        if rp < 0.002 or sd * (tpv - e) <= 0: continue
        Rv, how = walk(h, l, c, i + 1, 24, sd, e, slv, tpv); rows.append((int(t[i] // 86400), 10 * (Rv - cost(how, rp)), flat(int(t[i] // 86400)))); last = t[i]
summ("D годинний відкат у тихій монеті", rows)
# E ставка фінансування
FR = {}
for s in DC:
    p = os.path.join(FD, f"{s}.csv")
    if os.path.exists(p):
        f = pd.read_csv(p); f["d"] = (f.calc_time // 86400000).astype(int); FR[s] = f.groupby("d").last_funding_rate.sum()
FRd = pd.DataFrame(FR).sort_index().fillna(0)
rows = []
for d in days:
    if pd.Timestamp(int(d) * 86400, unit="s").day_of_week != 0 or d - 7 not in FRd.index or d + 7 > FRd.index.max(): continue
    pick = FRd.loc[d - 7:d - 1].mean().nlargest(5).index; earn = FRd.loc[d:d + 6, pick].sum().sum() * 400 - 5 * 400 * 0.004
    rows.append((d, earn, flat(d)))
summ("E ставка фінансування (спот + ф'ючерс)", rows)
