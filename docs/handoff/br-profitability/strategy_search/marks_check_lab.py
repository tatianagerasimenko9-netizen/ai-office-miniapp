"""READ-ONLY. ПЕРЕВІРКА ПОЗНАЧОК НА ЖИВИХ ПРАВИЛАХ (05.12.2026, власниця: «прийшла купа ВІДСКОКІВ, і скрізь написано НЕ БРАТИ — чи перевіряв ти ці умови на ЇХНІЙ історії?
і перевернутий СВІНГ — у які дні торгувати і як він прив'язується до решти?»). Записано ДО запуску. ГІПОТЕЗА.
ЧАСТИНА 1. ВІДСКОК — САМЕ ЖИВІ ПРАВИЛА (bounce_feat_wide: дно ≥ 1 тесту, падіння > 20% за тиждень, BTC підтвердив — K ≥ 1, F = 2, T = 1; 72 монети + широка група, 2020–2026; ціль 3R,
  комісія 0,10%). Позначка зараз: «BTC за добу проти нас > 2% — НЕ БРАТИ» (перевірено в журналі CQ на ШИРОКОМУ журналі відскоків, не на цих правилах). Тут: BTC за 24 год до входу
  (з годинних свічок Binance) — ≤ −2% / −2…0 / > 0; також ≤ −5% і ≤ −10%; по періодах P1 2020–21 / P2 2022–23 / P3 2024–26 / лише 2026 і в незалежній широкій групі.
  «ПОЗНАЧКА ПРАВИЛЬНА» = «BTC ≤ −2%» гірше за решту в кожному періоді й у широкій групі.
ЧАСТИНА 2. ПЕРЕВЕРНУТИЙ СВІНГ (журнал DI: LONG RSI2 у боковику BTC → SHORT): $ на угоду за днем тижня входу (пн…нд, і «ср–пт» проти решти), за BTC за 24 год (для SHORT «проти» = BTC
  виріс > 0 / > 2%), за «перегрівом» не застосовується. Порівняння зі звичайним СВІНГ (ті самі розбивки). По роках.
Використання: marks_check_lab.py SW_TRADES BOUNCE_FEAT_WIDE"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]); BNF = pd.read_csv(sys.argv[2]); pr = lambda *a: print(*a, flush=True)
FEE, SLP = 0.001, 0.0005; SYMS = sorted(set(SW.sym) | {"BTCUSDT"})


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
    d = dt.date(2021, 9, 1)
    while d <= dt.date(2026, 11, 1): jobs.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
H1 = {}
if os.environ.get("RF_FAKE"):
    rg = np.random.default_rng(1); jobs = []
    for s_ in SYMS:
        n_ = 24 * 365 * 5 + 24 * 150; t_ = 1630454400 + 3600 * np.arange(n_); c_ = 100 * np.exp(np.cumsum(rg.normal(0, 0.007, n_))); H1[s_] = list(zip(t_, c_ * 1.003, c_ * 0.997, c_))
with ThreadPoolExecutor(32) as ex:
    for s, r in ex.map(kl, jobs): H1.setdefault(s, []).extend(r)
H1 = {s: np.array(sorted(set(v))) for s, v in H1.items() if v}
pr(f"годинні свічки: {len(H1)} монет")


def walk(h, l, c, i0, n, side, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if side > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if side > 0 else (l[j] <= tp): return side * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return side * (c[j] - e) / risk, "time"
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp


def walk(h, l, c, i0, n, side, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if side > 0 else (h[j] >= sl): return -1.0, "sl"
        if (h[j] >= tp) if side > 0 else (l[j] <= tp): return side * (tp - e) / risk, "tp"
    j = min(len(c), i0 + n) - 1; return side * (c[j] - e) / risk, "time"
cost = lambda how, rp: (FEE + SLP + (SLP if how == "sl" else 0.0)) / rp



b = H1["BTCUSDT"]; BT, BC = b[:, 0], b[:, 3]
def btc24(ts):
    i = int(np.searchsorted(BT, ts, side="right")) - 1
    if i < 24 or i >= len(BC): return np.nan
    return 100 * (BC[i] / BC[i - 24] - 1)
# ---------- 1. ВІДСКОК ----------
E = BNF[(BNF.K >= 1) & (BNF.F == 2) & (BNF["T"] == 1)].copy(); E["b24"] = [btc24(t) for t in E.tf]; E["y"] = pd.to_datetime(E.te, unit="s").dt.year
hr = E.groupby("te").usd.transform("size"); E["pack"] = np.where(hr >= 10, "10+", np.where(hr >= 3, "3–9", "1–2"))
M = E[E.grp.isin(["S", "C"])]; W = E[E.grp == "W"]
cell = lambda x: f"{x.usd.mean():+6.2f} ({len(x):4d})" if len(x) else "   —        "
pr(f"ЧАСТИНА 1. ВІДСКОК (живі правила): 72 монети {len(M)} сигналів ${M.usd.mean():+.2f} на сигнал; широка група {len(W)} ${W.usd.mean():+.2f}. $ на сигнал (кількість)")
pr(f"{'BTC за 24 год до входу':30s} {'P1 2020–21':>14s} | {'P2 2022–23':>14s} | {'P3 2024–26':>14s} || {'лише 2026':>14s} || {'широка група':>14s} || виграшних")
for nm, f in (("≤ −10%", lambda x: x.b24 <= -10), ("≤ −5%", lambda x: x.b24 <= -5), ("≤ −2% (зараз «НЕ БРАТИ»)", lambda x: x.b24 <= -2), ("−2…0%", lambda x: (x.b24 > -2) & (x.b24 <= 0)), ("> 0% (BTC за нас)", lambda x: x.b24 > 0), ("решта (> −2%)", lambda x: x.b24 > -2)):
    g = M[f(M)]; w = W[f(W)]
    pr(f"  {nm:28s} {cell(g[g.P_ == 'P1'])} | {cell(g[g.P_ == 'P2'])} | {cell(g[g.P_ == 'P3'])} || {cell(g[g.y == 2026])} || {cell(w)} || {100*(g.usd > 0).mean():.0f}%")
pr("  розмір пачки (скільки монет дали сигнал тієї ж години) × BTC ≤ −2%:")
for pk in ("1–2", "3–9", "10+"):
    for lab, f in (("BTC ≤ −2%", lambda x: x.b24 <= -2), ("BTC > −2%", lambda x: x.b24 > -2)):
        g = M[(M.pack == pk) & f(M)]; w = W[(W.pack == pk) & f(W)]
        pr(f"    пачка {pk:4s} · {lab:10s} {cell(g[g.P_ == 'P1'])} | {cell(g[g.P_ == 'P2'])} | {cell(g[g.P_ == 'P3'])} || {cell(g[g.y == 2026])} || {cell(w)}")
bad = M[M.b24 <= -2]; ok = M[M.b24 > -2]; wb = W[W.b24 <= -2]; wo = W[W.b24 > -2]
right = all(bad[bad.P_ == p].usd.mean() < ok[ok.P_ == p].usd.mean() for p in ("P1", "P2", "P3")) and wb.usd.mean() < wo.usd.mean()
pr(f"  ВИСНОВОК: позначка «BTC ≤ −2% — НЕ БРАТИ» для живого ВІДСКОКУ {'ПРАВИЛЬНА' if right else 'НЕ ПІДТВЕРДЖЕНА'} · рахунок 72 монети: усі ${M.usd.sum():+,.0f} · без «НЕ БРАТИ» ${ok.usd.sum():+,.0f} · лише «НЕ БРАТИ» ${bad.usd.sum():+,.0f}".replace(",", " "))

# ---------- 2. ПЕРЕВЕРНУТИЙ СВІНГ ----------
# ---------- СВІНГ: перерахунок як є / перевернуто / лімітний вхід ----------
SW["t_in"] = SW.ts + 14400; rows = []
for s, G in SW.groupby("sym"):
    if s not in H1: continue
    a = H1[s]; t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
    for q in G.itertuples():
        i = int(np.searchsorted(t, q.t_in))
        if i < 1 or i + 2 >= len(t) or abs(t[i] - q.t_in) > 60: continue
        sd = int(q.side); e = c[i - 1]; risk = e * q.risk_pct; sl = e - sd * risk; tp = e + sd * 6 * risk; rp = q.risk_pct
        R, how = walk(h, l, c, i, 240, sd, e, sl, tp); Rr, hr = walk(h, l, c, i, 240, -sd, e, e + sd * risk, e - sd * 6 * risk)
        lim = {}
        for k in (0.25, 0.5):
            L = e - sd * k * risk; fill = None
            for j in range(i, min(len(c), i + 72)):
                if (h[j] >= tp) if sd > 0 else (l[j] <= tp): break
                if (l[j] <= L) if sd > 0 else (h[j] >= L): fill = j; break
            if fill is None: lim[k] = np.nan; continue
            r2 = (L - sl) * sd / L
            if (l[fill] <= sl) if sd > 0 else (h[fill] >= sl): lim[k] = 10 * (-1.0 - cost("sl", r2)); continue
            R2, h2 = walk(h, l, c, fill + 1, 240 - (fill - i), sd, L, sl, tp); lim[k] = 10 * (R2 - cost(h2, r2))
        rows.append(dict(idx=q.Index, u=10 * (R - cost(how, rp)), ur=10 * (Rr - cost(hr, rp)), ul25=lim[0.25], ul50=lim[0.5], t_out=t[min(len(t) - 1, i + 239)] if how == "time" else np.nan))
P = pd.DataFrame(rows).set_index("idx"); SW = SW.join(P, how="inner"); SW["uo"] = 10 * (SW.r - (SLP + np.where(SW.why == "SL", SLP, 0.0)) / SW.risk_pct)
SW["t_out"] = SW.t_in + SW.hold * 14400; SW["d"] = (SW.t_in // 86400).astype(int) - 1
pr(f"СВІНГ: {len(SW)} угод; перерахунок на годинних ${SW.u.mean():+.2f} на угоду (у файлі ${SW.uo.mean():+.2f}; кореляція {SW.u.corr(SW.uo):.2f})")


BC_d = pd.Series(BC, index=(BT // 86400).astype(int)).groupby(level=0).last()
def flat30(d):
    c = BC_d.loc[d - 30:d].to_numpy() if (d - 30) in BC_d.index and d in BC_d.index else None
    if c is None or len(c) < 31: return False
    ch = c[-1] / c[0] - 1; er = abs(np.log(c[-1] / c[0])) / max(1e-12, np.abs(np.diff(np.log(c))).sum())
    return abs(ch) < 0.08 or er < 0.15
SW["flat"] = [flat30(int(d)) for d in SW.d]; SW["b24"] = [btc24(t) for t in SW.t_in]; SW["dow"] = pd.to_datetime(SW.t_in, unit="s").dt.day_of_week
F = SW[(SW.sig == "rsi2") & (SW.side > 0) & SW.flat].copy(); F["uf"] = F.ur; F["rel"] = -F.b24          # перевернутий SHORT: BTC проти = BTC росте
N = SW[~((SW.sig == "rsi2") & (SW.side > 0) & SW.flat)].copy(); N["uf"] = N.u; N["rel"] = N.side * N.b24
DN = ["пн", "вт", "ср", "чт", "пт", "сб", "нд"]
pr(f"\nЧАСТИНА 2. ПЕРЕВЕРНУТИЙ СВІНГ: {len(F)} угод, ${F.uf.mean():+.2f} на угоду (звичайний СВІНГ {len(N)} угод, ${N.uf.mean():+.2f})")
for nm, Z in (("перевернутий", F), ("звичайний СВІНГ", N)):
    pr(f"  {nm}: за днем тижня — " + " · ".join(f"{DN[k]} {Z[Z.dow == k].uf.mean():+.2f} ({(Z.dow == k).sum()})" for k in range(7)))
    a, b_ = Z[Z.dow.isin([2, 3, 4])], Z[~Z.dow.isin([2, 3, 4])]
    pr(f"     ср–пт ${a.uf.mean():+.2f} ({len(a)}) · інші дні ${b_.uf.mean():+.2f} ({len(b_)}) · по роках ср–пт/інші: " + " ".join(f"{y}:{a[a.y == y].uf.mean():+.2f}/{b_[b_.y == y].uf.mean():+.2f}" for y in sorted(Z.y.unique())))
    for lab, m in (("BTC за добу за нас (> 0)", Z.rel > 0), ("BTC проти 0…2%", (Z.rel <= 0) & (Z.rel > -2)), ("BTC проти > 2%", Z.rel <= -2)):
        q = Z[m]; pr(f"     {lab:26s} ${q.uf.mean():+.2f} ({len(q)}) · по роках " + " ".join(f"{y}:{q[q.y == y].uf.mean():+.2f}" for y in sorted(q.y.unique()) if (q.y == y).sum() >= 10))
