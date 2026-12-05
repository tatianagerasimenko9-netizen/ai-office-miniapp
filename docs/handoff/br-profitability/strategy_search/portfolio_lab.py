"""READ-ONLY. (1) ДЕ ПРОГРАЄ ІНТРАДЕЙ; (2) СВІНГ + ПЕРЕВЕРНУТИЙ СВІНГ + ВІДСКОК РАЗОМ: ЯК НЕ ВІДКРИВАТИ МАСОВО В ОДИН БІК (05.12.2026, власниця: «шукай»). Записано ДО запуску. ГІПОТЕЗА.
ЧАСТИНА 1. ІНТРАДЕЙ (td_signals: 12 монет, 2024–2026; 15-хв, до 48 год, стоп першим; витрати 0,10% + 0,05% (+0,05% на стопах)) — ЛИШЕ ТІ, ЩО НАДСИЛАЮТЬСЯ: без «BTC за добу проти > 2%»
  і без пачки (4+ монет в один бік протягом години або разом BTC і ETH). Ознаки на вхід: бік, монета, день тижня, 4-год блок доби UTC, розмір стопа %, зміна монети за 1/4/24 год у бік угоди,
  BTC за 4/24 год у бік угоди, RSI(14) на 15 хв, обсяг години до середнього за 24 год. НАВЧАННЯ 2024 → ПЕРЕВІРКА 2025 і 2026 окремо (межі п'ятірок — з навчання).
  Кандидат = навчання n ≥ 80 і ≤ −$0,50 на угоду; «ПІДТВЕРДЖЕНО» = і 2025, і 2026 у мінусі (n ≥ 30) і гірше за решту.
ЧАСТИНА 2. РАХУНОК З ТРЬОХ СИГНАЛІВ: СВІНГ (swmfe_trades, перераховано на годинних; LONG RSI2 у боковику BTC → перевернутий SHORT, як живий Офіс), ВІДСКОК (живі правила:
  bounce_feat_wide K ≥ 1, F = 2, T = 1, 72 монети, usd з файлу), період 2022-02…2026-11, ризик $10. Політики (усі записані до запуску):
  P0 як є · P1 не більше N відкритих в один бік (N = 10/15/20/30; новий сигнал понад ліміт — пропуск) · P2 ризик $5 для нового сигналу, коли вже ≥ N в один бік (N = 10/20) ·
  P3 не більше K нових в один бік за 24 год (K = 5/10) · P4 СВІНГ лише ср–пт (крім перевернутого) · P5 = P4 + P1 (N = 20).
  Показуємо: угод/міс, $ на угоду, виграшних %, усього, найбільше падіння (закриті угоди), найгірший місяць, мінусових місяців, найбільше одночасно в один бік.
  «КРАЩЕ» = падіння менше хоча б на 25% і прибуток / падіння вище, ніж у P0.
Використання: portfolio_lab.py SW_TRADES BOUNCE_FEAT_WIDE TD_SIG CANDLES_15M_DIR"""
import io, os, sys, zipfile, time, urllib.request, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
SW = pd.read_csv(sys.argv[1]); BNF = pd.read_csv(sys.argv[2]); TDS = pd.read_csv(sys.argv[3]); CD15 = sys.argv[4]; pr = lambda *a: print(*a, flush=True)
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



b = H1["BTCUSDT"]; BT, BCL = b[:, 0], b[:, 3]
def btc_ch(ts, hrs):
    i = int(np.searchsorted(BT, ts, side="right")) - 1
    return np.nan if i < hrs else 100 * (BCL[i] / BCL[i - hrs] - 1)
def rsi_at(c, i, n=14):
    if i < n * 3: return np.nan
    d = np.diff(c[i - n * 3:i + 1]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean().iloc[-1]; dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean().iloc[-1]
    return 100 - 100 / (1 + up / dn) if dn > 0 else 100.0
def feat(t, h, l, c, v, i, sd):
    g = lambda k: sd * 100 * (c[i - 1] / c[i - 1 - k] - 1) if i - 1 - k >= 0 else np.nan
    vh = v[max(0, i - 4):i].sum(); v24 = v[max(0, i - 96):i].sum() / 24 if i >= 96 else np.nan
    return {"r1": g(4), "r4": g(16), "r24": g(96), "rsi": rsi_at(c, i - 1), "volx": vh / v24 if v24 and v24 > 0 else np.nan}
# ---------- ІНТРАДЕЙ ----------
trows = []
for s, G in TDS.groupby("sym"):
    try: d = pd.read_csv(f"{CD15}/{s}/15m.csv").drop_duplicates("open_time").sort_values("open_time")
    except Exception: continue
    t = d.open_time.to_numpy(float); h, l, c = (d[k].to_numpy(float) for k in ("high", "low", "close")); v = d["volume"].to_numpy(float) if "volume" in d else np.ones(len(c)); busy = 0.0
    for q in G.sort_values("ts").itertuples(index=False):
        if q.ts < busy: continue
        i = int(np.searchsorted(t, q.ts))
        if i >= len(t) - 2 or abs(t[i] - q.ts) > 900: continue
        sd = int(q.side); risk = sd * (q.e - q.sl); rp = risk / q.e; tR = abs(q.tp - q.e) / risk
        R, how = walk(h, l, c, i, 192, sd, q.e, q.sl, q.tp); Rr, hr = walk(h, l, c, i, 192, -sd, q.e, q.e + sd * risk, q.e - sd * tR * risk)
        busy = t[min(len(t) - 1, i + 191)]
        trows.append(dict(sym=s, side=sd, ts=q.ts, i=i, rp=rp, y=pd.Timestamp(q.ts, unit="s").year, u=10 * (R - cost(how, rp)), feat=feat(t, h, l, c, v, i, sd)))

TD = pd.DataFrame(trows); F = pd.json_normalize(TD.feat); TD = pd.concat([TD.drop(columns="feat"), F], axis=1)
TD["b4"] = [btc_ch(x, 4) for x in TD.ts]; TD["b24"] = [btc_ch(x, 24) for x in TD.ts]; TD["b4s"] = TD.side * TD.b4; TD["b24s"] = TD.side * TD.b24
TD["hr"] = TD.groupby([TD.ts // 3600, TD.side]).sym.transform("size"); TD["btceth"] = TD.groupby([TD.ts // 3600, TD.side]).sym.transform(lambda x: int({"BTCUSDT", "ETHUSDT"} <= set(x)))
SENT = TD[(TD.b24s > -2) & (TD.hr < 4) & (TD.btceth == 0)].copy()
SENT["dow"] = pd.to_datetime(SENT.ts, unit="s").dt.day_of_week; SENT["blk"] = (pd.to_datetime(SENT.ts, unit="s").dt.hour // 4) * 4; SENT["stop"] = 100 * SENT.rp; SENT["sd"] = np.where(SENT.side > 0, "LONG", "SHORT")
pr(f"ЧАСТИНА 1. ІНТРАДЕЙ: усього {len(TD)} угод (${TD.u.mean():+.2f}); надсилаються {len(SENT)} (${SENT.u.mean():+.2f}, виграшних {100*(SENT.u > 0).mean():.0f}%) · по роках " + " ".join(f"{y}:{SENT[SENT.y == y].u.mean():+.2f} ({(SENT.y == y).sum()})" for y in sorted(SENT.y.unique())))
TR, TE = SENT[SENT.y == 2024], SENT[SENT.y >= 2025]
CAT = {"sd": "бік", "sym": "монета", "dow": "день тижня (0 = пн)", "blk": "4-годинний блок (UTC)"}
NUM = {"stop": "розмір стопа %", "r1": "монета за 1 год у бік угоди", "r4": "монета за 4 год у бік угоди", "r24": "монета за 24 год у бік угоди", "b4s": "BTC за 4 год у бік угоди",
       "b24s": "BTC за 24 год у бік угоди", "rsi": "RSI 15 хв", "volx": "обсяг години до середнього"}
cands = []
for c_, nm in CAT.items():
    for val, g in TR.groupby(c_):
        if len(g) >= 80 and g.u.mean() <= -0.5: cands.append((f"{nm} = {val}", lambda x, c_=c_, val=val: x[c_] == val))
for c_, nm in NUM.items():
    qs = np.nanquantile(TR[c_], [0.2, 0.4, 0.6, 0.8]); e_ = [-np.inf, *qs, np.inf]
    for k in range(5):
        f = lambda x, c_=c_, lo=e_[k], hi=e_[k + 1]: (x[c_] > lo) & (x[c_] <= hi); g = TR[f(TR)]
        if len(g) >= 80 and g.u.mean() <= -0.5: cands.append((f"{nm} у {k + 1}-й п'ятірці ({e_[k]:.3g}…{e_[k + 1]:.3g})", f))
pr(f"  кандидатів з навчання 2024: {len(cands)}"); okc = []
for nm, f in cands:
    a, bb = TR[f(TR)], TE[f(TE)]; r_ = TE[~f(TE)]; y5, y6 = bb[bb.y == 2025], bb[bb.y == 2026]
    good = len(y5) >= 30 and len(y6) >= 30 and y5.u.mean() < 0 and y6.u.mean() < 0 and bb.u.mean() < r_.u.mean(); okc += [(nm, f)] if good else []
    pr(f"  {nm:60s} 2024 {a.u.mean():+.2f} ({len(a)}) → 2025 {y5.u.mean():+.2f} ({len(y5)}) · 2026 {y6.u.mean():+.2f} ({len(y6)}) · решта {r_.u.mean():+.2f}" + ("   <<< ПІДТВЕРДЖЕНО" if good else ""))
pr("  ПІДТВЕРДЖЕНО: " + ("; ".join(n for n, _ in okc) if okc else "НІЧОГО"))
if okc:
    m = np.zeros(len(TE), bool)
    for _, f in okc: m |= f(TE).to_numpy()
    for lab, Z in (("2025–2026 як є", TE), ("2025–2026 без них", TE[~m])): pr(f"  {lab}: угод {len(Z)} · виграшних {100*(Z.u > 0).mean():.0f}% · ${Z.u.mean():+.2f} · усього ${Z.u.sum():+,.0f}".replace(",", " "))

# ---------- ЧАСТИНА 2 ----------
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


BD = pd.Series(BCL, index=(BT // 86400).astype(int)).groupby(level=0).last()
def flat30(d):
    if (d - 30) not in BD.index or d not in BD.index: return False
    c_ = BD.loc[d - 30:d].to_numpy(); ch = c_[-1] / c_[0] - 1; er = abs(np.log(c_[-1] / c_[0])) / max(1e-12, np.abs(np.diff(np.log(c_))).sum())
    return abs(ch) < 0.08 or er < 0.15
SW["flat"] = [flat30(int(d)) for d in SW.d]; fl = (SW.sig == "rsi2") & (SW.side > 0) & SW.flat
SW["side_f"] = np.where(fl, -1, SW.side); SW["uf"] = np.where(fl, SW.ur, SW.u); SW["flip"] = fl; SW["dow"] = pd.to_datetime(SW.t_in, unit="s").dt.day_of_week
A = pd.DataFrame({"src": "СВІНГ", "t_in": SW.t_in, "t_out": SW.t_out, "side": SW.side_f, "u": SW.uf, "flip": SW.flip, "dow": SW.dow})
E = BNF[(BNF.K >= 1) & (BNF.F == 2) & (BNF["T"] == 1) & BNF.grp.isin(["S", "C"])]
B = pd.DataFrame({"src": "ВІДСКОК", "t_in": E.tf, "t_out": E.te, "side": 1, "u": E.usd, "flip": False, "dow": pd.to_datetime(E.tf, unit="s").dt.day_of_week})
ALL = pd.concat([A, B], ignore_index=True); ALL = ALL[(ALL.t_in >= A.t_in.min()) & (ALL.t_in <= A.t_in.max())].sort_values("t_in").reset_index(drop=True)
pr(f"\nЧАСТИНА 2. РАХУНОК: СВІНГ {len(A)} (з них перевернутих {int(A.flip.sum())}) + ВІДСКОК {int((ALL.src == 'ВІДСКОК').sum())} угод")


def run(df, cap=None, half_at=None, perday=None):
    open_ = []; took = []; w = []; recent = []; mx = {1: 0, -1: 0}
    for r in df.itertuples():
        open_ = [o for o in open_ if o[0] > r.t_in]; recent = [x for x in recent if x[0] > r.t_in - 86400]
        same = sum(1 for o in open_ if o[1] == r.side)
        if cap is not None and same >= cap: continue
        if perday is not None and sum(1 for x in recent if x[1] == r.side) >= perday: continue
        k = 0.5 if (half_at is not None and same >= half_at) else 1.0
        open_.append((r.t_out, r.side)); recent.append((r.t_in, r.side)); took.append(r.Index); w.append(k); mx[r.side] = max(mx[r.side], same + 1)
    Z = df.loc[took].copy(); Z["uu"] = Z.u.to_numpy() * np.array(w)
    o = np.argsort(Z.t_out.to_numpy()); e = np.cumsum(Z.uu.to_numpy()[o]); dd = (e - np.maximum.accumulate(e)).min()
    mo = Z.uu.groupby(pd.to_datetime(Z.t_out, unit="s").dt.to_period("M")).sum(); months = (df.t_in.max() - df.t_in.min()) / 86400 / 30.44
    return dict(n=len(Z), nm=len(Z) / months, per=Z.uu.mean(), win=100 * (Z.u > 0).mean(), tot=Z.uu.sum(), dd=dd, worst=mo.min(), neg=100 * (mo < 0).mean(), mx=max(mx.values()))
fmt = lambda s: (f"угод {s['n']} ({s['nm']:.0f}/міс) · ${s['per']:+.2f} на угоду · виграшних {s['win']:.0f}% · усього ${s['tot']:+,.0f} · падіння ${s['dd']:,.0f} · прибуток/падіння {s['tot']/abs(s['dd']):.1f}"
                 f" · найгірший місяць ${s['worst']:+,.0f} · мінусових міс. {s['neg']:.0f}% · найбільше одночасно в один бік {s['mx']}").replace(",", " ")
base = run(ALL); pr(f"  P0 як є: {fmt(base)}")
def show(lab, s):
    better = abs(s["dd"]) <= 0.75 * abs(base["dd"]) and s["tot"] / abs(s["dd"]) > base["tot"] / abs(base["dd"])
    pr(f"  {lab}: {fmt(s)}" + ("   <<< КРАЩЕ" if better else ""))
for N in (10, 15, 20, 30): show(f"P1 не більше {N} в один бік", run(ALL, cap=N))
for N in (10, 20): show(f"P2 $5, коли вже ≥ {N} в один бік", run(ALL, half_at=N))
for K in (5, 10): show(f"P3 не більше {K} нових в один бік за добу", run(ALL, perday=K))
P4 = ALL[(ALL.src != "СВІНГ") | ALL.flip | ALL.dow.isin([2, 3, 4])].reset_index(drop=True)
show("P4 СВІНГ лише ср–пт (перевернутий і ВІДСКОК — завжди)", run(P4)); show("P5 = P4 + не більше 20 в один бік", run(P4, cap=20))
for src in ("СВІНГ", "ВІДСКОК"): pr(f"  окремо {src}: {fmt(run(ALL[ALL.src == src].reset_index(drop=True)))}")
