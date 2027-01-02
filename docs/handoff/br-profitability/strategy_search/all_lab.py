"""READ-ONLY. УСІ СИГНАЛИ РАЗОМ НА ІСТОРІЇ З НОВИМИ ПРАВИЛАМИ (06.12.2026, власниця: «візьми всі мої сигнали з урахуванням нових можливостей і прорахуй на всій історії:
скільки заробили б, яка просадка — з днями, рівнями, відскоками, режимом ринку»). Записано ДО запуску. ГІПОТЕЗИ; ризик $10 на сигнал; витрати 0,10% + 0,05% (+0,05% на стопах).
СИГНАЛИ: СВІНГ (swmfe_trades, перераховано на годинних; LONG RSI2 у боковику BTC → перевернутий SHORT, як живий Офіс) · ВІДСКОК (живі правила, bounce_feat_wide) ·
  ІНТРАДЕЙ (12 монет, 2024–2026, лише ті, що надсилаються: без «BTC за добу проти > 2%» і без пачок) · ПОВТОР (правило office_td/repeat.py: СВІНГ SHORT ≥5R, 0,618, повернення ≤3 дн,
  стоп +0,25, ціль пів шляху, до 60 дн).
НАБОРИ ПРАВИЛ (кожен додає одне до попереднього):
  S0 «як було до 06.12»: СВІНГ (з перевернутим) + ВІДСКОК + ІНТРАДЕЙ.
  S1 + ПОВТОР без п'ятниці (як зараз у коді).
  S2 + СВІНГ лише ср–пт (перевернутий завжди) — журнал DO.
  S3 + ІНТРАДЕЙ без двох підтверджених кишень (монета за 24 год уже +2,1…4,0% у бік угоди; BTC за 4 год проти > 0,3%) — журнал DO.
  S4 + не більше 20 відкритих угод в один бік.
  S5 + ПОВТОР не на бичачому ринку (BTC вище 200-денної і не боковик).
  ДОПОВНЕННЯ (журнал DV, СВІНГ-пачки кращі): S3b/S3c = S3, але СВІНГ у пн/вт/сб/нд теж беремо, якщо на тому самому барі 10+ / 5+ СВІНГів в один бік.
Два періоди: 2022-02…2026-11 (без ІНТРАДЕЮ — історії немає) і 2024-01…2026-11 (усі чотири). Показуємо: угод/міс, $ на угоду, виграшних %, усього, найбільше падіння (закриті угоди),
  найгірший місяць, мінусових місяців %, по роках; окремо внесок кожного сигналу.
Використання: all_lab.py SW_TRADES BOUNCE_FEAT_WIDE TD_SIG CANDLES_15M_DIR"""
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
    out = {"r1": g(4), "r4": g(16), "r24": g(96), "rsi": rsi_at(c, i - 1), "volx": vh / v24 if v24 and v24 > 0 else np.nan}
    try:                                                                  # v75: «імпульс» на вході (журнал HJ): за вчорашнім екстремумом, тренд 1h, RSI 1h
        day0 = (t[i] // 86400) * 86400; j0 = int(np.searchsorted(t, day0)); jy = int(np.searchsorted(t, day0 - 86400))
        dr = [h[int(np.searchsorted(t, day0 - k * 86400)):int(np.searchsorted(t, day0 - (k - 1) * 86400))] for k in range(1, 15)]
        dl = [l[int(np.searchsorted(t, day0 - k * 86400)):int(np.searchsorted(t, day0 - (k - 1) * 86400))] for k in range(1, 15)]
        A = np.mean([a.max() - b.min() for a, b in zip(dr, dl) if len(a)]); e = c[i - 1]
        out["beyond_y"] = sd * (e - (h[jy:j0].max() if sd > 0 else l[jy:j0].min())) / A
        c1h = c[i - 240:i][3::4]; em = pd.Series(c1h).ewm(span=20, adjust=False).mean().iloc[-1]; out["tr1h"] = sd * (c1h[-1] / em - 1)
        r1 = rsi_at(c1h, len(c1h) - 1); out["rsi1h"] = r1 if sd > 0 else 100 - r1
    except Exception:
        out.update(beyond_y=np.nan, tr1h=np.nan, rsi1h=np.nan)
    return out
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
        _uf = {}
        for _f in (0.008, 0.010):                                       # v73: той самий сигнал, стоп не ближче _f від входу, ризик $10 (журнал HI)
            _d = max(risk, q.e * _f); _R, _h = walk(h, l, c, i, 192, sd, q.e, q.e - sd * _d, q.tp); _uf[_f] = 10 * (_R - cost(_h, _d / q.e))
        trows.append(dict(sym=s, side=sd, ts=q.ts, i=i, rp=rp, y=pd.Timestamp(q.ts, unit="s").year, u=10 * (R - cost(how, rp)), u08=_uf[0.008], u10=_uf[0.010], feat=feat(t, h, l, c, v, i, sd)))

TD = pd.DataFrame(trows); F = pd.json_normalize(TD.feat); TD = pd.concat([TD.drop(columns="feat"), F], axis=1)
TD["b4"] = [btc_ch(x, 4) for x in TD.ts]; TD["b24"] = [btc_ch(x, 24) for x in TD.ts]; TD["b4s"] = TD.side * TD.b4; TD["b24s"] = TD.side * TD.b24
TD["hr"] = TD.groupby([TD.ts // 3600, TD.side]).sym.transform("size"); TD["btceth"] = TD.groupby([TD.ts // 3600, TD.side]).sym.transform(lambda x: int({"BTCUSDT", "ETHUSDT"} <= set(x)))
SENT = TD[(TD.b24s > -2) & (TD.hr < 4) & (TD.btceth == 0)].copy()
SENT["dow"] = pd.to_datetime(SENT.ts, unit="s").dt.day_of_week; SENT["blk"] = (pd.to_datetime(SENT.ts, unit="s").dt.hour // 4) * 4; SENT["stop"] = 100 * SENT.rp; SENT["sd"] = np.where(SENT.side > 0, "LONG", "SHORT")
pr(f"ЧАСТИНА 1. ІНТРАДЕЙ: усього {len(TD)} угод (${TD.u.mean():+.2f}); надсилаються {len(SENT)} (${SENT.u.mean():+.2f}, виграшних {100*(SENT.u > 0).mean():.0f}%) · по роках " + " ".join(f"{y}:{SENT[SENT.y == y].u.mean():+.2f} ({(SENT.y == y).sum()})" for y in sorted(SENT.y.unique())))
TD = TD.copy(); TD["pocket"] = ((TD.r24 > 2.1) & (TD.r24 <= 4.0)) | (TD.b4s < -0.3)
SENT = TD[(TD.b24s > -2) & (TD.hr < 4) & (TD.btceth == 0)].copy()
pr(f"ІНТРАДЕЙ: надсилаються {len(SENT)} (${SENT.u.mean():+.2f}); з них у двох кишенях {int(SENT.pocket.sum())} (${SENT[SENT.pocket].u.mean():+.2f}), решта ${SENT[~SENT.pocket].u.mean():+.2f}")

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
A["sig"] = SW.sig.to_numpy(); A["sym"] = SW.sym.to_numpy(); A["volx"] = SW.volx.to_numpy(); A["risk_pct"] = SW.risk_pct.to_numpy(); A["rsi"] = SW.rsi.to_numpy()
A["n"] = A.groupby([(A.t_in // 14400).astype(int), "side"]).u.transform("size")   # скільки СВІНГів в один бік на тому самому 4-год барі (пачка; журнал DV)
E = BNF[(BNF.K >= 1) & (BNF.F == 2) & (BNF["T"] == 1) & BNF.grp.isin(["S", "C"])]
B = pd.DataFrame({"src": "ВІДСКОК", "sym": E.sym, "t_in": E.tf, "t_out": E.te, "side": 1, "u": E.usd, "flip": False, "dow": pd.to_datetime(E.tf, unit="s").dt.day_of_week})
# ---------- ПОВТОР ----------
B4 = {}
for s, a_ in H1.items():
    g = pd.DataFrame(a_, columns=["t", "h", "l", "c"]); g["b"] = (g.t // 14400) * 14400
    q_ = g.groupby("b").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(); B4[s] = (q_.b.to_numpy(float), q_.h.to_numpy(), q_.l.to_numpy(), q_.c.to_numpy())
def walk2(h, l, c, i0, n, sd, e, sl, tp):
    risk = abs(e - sl)
    for j in range(i0, min(len(c), i0 + n)):
        if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, "sl", j
        if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk, "tp", j
    j = min(len(c), i0 + n) - 1; return sd * (c[j] - e) / risk, "time", j
BMA = BD.rolling(200, min_periods=150).mean()
def regime3(ts):
    d = int(ts // 86400) - 1
    if d not in BD.index or pd.isna(BMA.get(d, np.nan)): return "—"
    if flat30(d): return "боковик"
    return "бик" if BD.loc[d] > BMA.loc[d] else "ведмідь"
rp_rows = []; busy = {}
SWo = pd.read_csv(sys.argv[1]).sort_values("ts")
for r in SWo.itertuples():
    if r.sym not in B4 or int(r.side) != -1: continue
    t4, H4, L4, C4 = B4[r.sym]; i = int(np.searchsorted(t4, r.ts))
    if i >= len(C4) - 10 or abs(t4[i] - r.ts) > 1 or busy.get(r.sym, -1) >= i: continue
    sd = -1; e = C4[i]; R = e * r.risk_pct; sl0 = e + R; tp0 = e - 6 * R; end = min(len(C4) - 1, i + 60)
    for j in range(i + 1, min(len(C4), i + 61)):
        if H4[j] >= sl0 or L4[j] <= tp0: end = j; break
    busy[r.sym] = end; m = e; jk = None
    for j in range(i + 1, end + 1):
        m = min(m, L4[j])
        if (e - m) / R >= 5: jk = j; break
    if jk is None: continue
    jm, mm = jk, m
    for j in range(jk + 1, end + 1):
        if L4[j] < mm: mm, jm = L4[j], j
    imp = e - mm; Z = mm + 0.618 * imp; jb = None; W1 = min(len(C4), jm + 361)
    for j in range(jm + 1, W1):
        if L4[j] < mm: break
        if C4[j] > Z: jb = j; break
    if jb is None: continue
    for q in range(jb + 1, min(W1, jb + 19)):
        if C4[q] < Z:
            ent = C4[q]; slv = Z + 0.25 * imp; tpv = (ent + mm) / 2; rp = (slv - ent) / ent
            if rp < 0.003: break
            Rv, how, jx = walk2(H4, L4, C4, q + 1, 360, -1, ent, slv, tpv); tin = t4[q] + 14400
            alt = {}
            for hd in (10, 20, 30):
                Ra, ha, ja = walk2(H4, L4, C4, q + 1, hd * 6, -1, ent, slv, tpv); alt[f"u{hd}"] = 10 * (Ra - cost(ha, rp)); alt[f"d{hd}"] = (t4[ja] + 14400 - tin) / 86400
            rp_rows.append(dict(src="ПОВТОР", sym=r.sym, t_in=tin, t_out=t4[jx] + 14400, side=-1, u=10 * (Rv - cost(how, rp)), flip=False, dow=pd.Timestamp(tin, unit="s").day_of_week, reg=regime3(tin), rp=rp, **alt))
            break
RPd = pd.DataFrame(rp_rows); pr(f"ПОВТОР: {len(RPd)} угод · ${RPd.u.mean():+.2f} · виграшних {100*(RPd.u > 0).mean():.0f}% · без п'ятниці {len(RPd[RPd.dow != 4])} (${RPd[RPd.dow != 4].u.mean():+.2f})")
C_ = pd.DataFrame({"src": "ІНТРАДЕЙ", "sym": SENT.sym, "t_in": SENT.ts, "t_out": SENT.ts + 48 * 3600, "side": SENT.side, "u": SENT.u, "flip": False, "dow": pd.to_datetime(SENT.ts, unit="s").dt.day_of_week, "pocket": SENT.pocket})
ALL = pd.concat([A.assign(reg="", pocket=False), B.assign(reg="", pocket=False), RPd.assign(pocket=False), C_.assign(reg="")], ignore_index=True)
ALL = ALL[(ALL.t_in >= A.t_in.min()) & (ALL.t_in <= A.t_in.max())].sort_values("t_in").reset_index(drop=True)
pr("сигналів: " + " · ".join(f"{k} {v}" for k, v in ALL.src.value_counts().items()))


def run(df, cap=None):
    open_ = []; took = []; mx = {1: 0, -1: 0}
    for r in df.itertuples():
        open_ = [o for o in open_ if o[0] > r.t_in]; same = sum(1 for o in open_ if o[1] == r.side)
        if cap is not None and same >= cap: continue
        open_.append((r.t_out, r.side)); took.append(r.Index); mx[r.side] = max(mx[r.side], same + 1)
    Z = df.loc[took].copy(); o = np.argsort(Z.t_out.to_numpy()); eq = np.cumsum(Z.u.to_numpy()[o]); dd = (eq - np.maximum.accumulate(eq)).min()
    mo = Z.u.groupby(pd.to_datetime(Z.t_out, unit="s").dt.to_period("M")).sum(); months = (df.t_in.max() - df.t_in.min()) / 86400 / 30.44
    yr = Z.u.groupby(pd.to_datetime(Z.t_out, unit="s").dt.year).sum()
    return dict(n=len(Z), nm=len(Z) / months, per=Z.u.mean(), win=100 * (Z.u > 0).mean(), tot=Z.u.sum(), dd=dd, worst=mo.min(), neg=100 * (mo < 0).mean(), mx=max(mx.values()),
                yr=" ".join(f"{y}:{v:+,.0f}" for y, v in yr.items()).replace(",", " "), by=" · ".join(f"{k} {len(g)} угод ${g.u.sum():+,.0f}" for k, g in Z.groupby("src")).replace(",", " "))
fmt = lambda s: (f"угод {s['n']} ({s['nm']:.0f}/міс) · ${s['per']:+.2f}/угоду · виграшних {s['win']:.0f}% · УСЬОГО ${s['tot']:+,.0f} · ПАДІННЯ ${s['dd']:,.0f} · прибуток/падіння {s['tot']/abs(s['dd']):.1f}"
                 f" · найгірший місяць ${s['worst']:+,.0f} · мінусових міс. {s['neg']:.0f}% · одночасно в один бік до {s['mx']}\n      по роках {s['yr']}\n      внесок: {s['by']}").replace(",", " ")
def sets(D):
    S0 = D[D.src != "ПОВТОР"]
    S1 = D[(D.src != "ПОВТОР") | (D.dow != 4)]
    S2 = S1[(S1.src != "СВІНГ") | S1.flip | S1.dow.isin([2, 3, 4])]
    S3 = S2[~((S2.src == "ІНТРАДЕЙ") & S2.pocket.astype(bool))]
    S5 = S3[~((S3.src == "ПОВТОР") & (S3.reg == "бик"))]
    S1n = S1.copy(); S1n["n"] = S1n["n"].fillna(0)
    S3b = S1n[(S1n.src != "СВІНГ") | S1n.flip | S1n.dow.isin([2, 3, 4]) | (S1n.n >= 10)]; S3b = S3b[~((S3b.src == "ІНТРАДЕЙ") & S3b.pocket.astype(bool))]
    S3c = S1n[(S1n.src != "СВІНГ") | S1n.flip | S1n.dow.isin([2, 3, 4]) | (S1n.n >= 5)]; S3c = S3c[~((S3c.src == "ІНТРАДЕЙ") & S3c.pocket.astype(bool))]
    return [("S0 як було до 06.12", S0, None), ("S1 + ПОВТОР без п'ятниці", S1, None), ("S2 + СВІНГ лише ср–пт", S2, None), ("S3 + ІНТРАДЕЙ без двох кишень", S3, None),
            ("S3b = S3 + СВІНГ у пн/вт/сб/нд, якщо 10+ в один бік на барі", S3b, None), ("S3c = S3 + СВІНГ у пн/вт/сб/нд, якщо 5+ в один бік на барі", S3c, None),
            ("S4 + не більше 20 в один бік", S3, 20), ("S5 + ПОВТОР не на бичачому ринку", S5, 20)]
for lab, lo in (("2022-02…2026-11 (СВІНГ, ВІДСКОК, ПОВТОР; ІНТРАДЕЮ на цій історії немає)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    pr(f"\n=== {lab} ===")
    for nm, df, cap in sets(D.reset_index(drop=True)):
        pr(f"  {nm}: {fmt(run(df.reset_index(drop=True), cap=cap))}")
pr("\nОКРЕМО ПОВТОР за режимом і днем: " + " · ".join(f"{k} {len(g)} ${g.u.mean():+.2f}" for k, g in RPd.groupby("reg")) + " | " + " · ".join(f"{['пн','вт','ср','чт','пт','сб','нд'][k]} {len(g)} ${g.u.mean():+.2f}" for k, g in RPd.groupby("dow")))

# ---------- КАПІТАЛ І РЕІНВЕСТУВАННЯ (06.12.2026, власниця: «якщо капітал $10 000? якщо не виводити, а збільшувати ризик разом із рахунком — корисно чи шкодить?») ----------
import heapq
def compound(df, C0, mode, pct=0.0025):
    """mode: 'fixed10' — $10 завжди; 'fixpct' — pct від початкового капіталу; 'comp' — pct від поточного рахунку (закриті угоди до моменту входу). Повертає кінцевий капітал, найбільшу просадку %, найгірший місяць $."""
    df = df.sort_values("t_in"); eq = C0; pend = []; curve = []
    for r in df.itertuples():
        while pend and pend[0][0] <= r.t_in: t_, pnl = heapq.heappop(pend); eq += pnl; curve.append((t_, eq))
        risk = 10.0 if mode == "fixed10" else (C0 * pct if mode == "fixpct" else max(0.0, eq) * pct)
        heapq.heappush(pend, (r.t_out, r.u / 10.0 * risk))
    while pend: t_, pnl = heapq.heappop(pend); eq += pnl; curve.append((t_, eq))
    e = np.array([C0] + [x[1] for x in curve]); dd = (e / np.maximum.accumulate(e) - 1).min()
    s = pd.Series([x[1] for x in curve], index=pd.to_datetime([x[0] for x in curve], unit="s")); mo = s.resample("ME").last().ffill(); mch = mo.diff().fillna(mo.iloc[0] - C0)
    return eq, 100 * dd, mch.min()
pr("\n=== КАПІТАЛ І РЕІНВЕСТУВАННЯ: набір S3b (СВІНГ ср–пт + 10+ разом в інші дні, ІНТРАДЕЙ без кишень, ПОВТОР без пт) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    df = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"]
    pr(f"  {lab}:")
    for C0 in (4000, 10000):
        for nm, mode, pct in (("$10 на угоду завжди", "fixed10", 0), ("0,25% від початкового", "fixpct", 0.0025), ("0,25% від поточного (реінвест)", "comp", 0.0025),
                              ("0,5% від початкового", "fixpct", 0.005), ("0,5% від поточного (реінвест)", "comp", 0.005)):
            eq, dd, wm = compound(df, C0, mode, pct)
            m_ = lambda x, sg="": format(x, sg + ",.0f").replace(",", " ")
            pr(f"    капітал ${m_(C0)} · {nm}: кінець ${m_(eq)} (прибуток ${m_(eq - C0, '+')}, {100*(eq / C0 - 1):+.0f}%) · найбільша просадка {dd:.0f}% · найгірший місяць ${m_(wm, '+')}")

# ---------- ЯК ВИГЛЯДАЄ ПАДІННЯ РАХУНКУ (06.12.2026, власниця: «найгірше тимчасове падіння — це як? за день, тиждень, місяць? до чого себе готувати») ----------
pr("\n=== ПАДІННЯ РАХУНКУ: набір S3b, $10 на угоду (за закритими угодами) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    df = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].sort_values("t_out")
    s = pd.Series(df.u.to_numpy(), index=pd.to_datetime(df.t_out.to_numpy(), unit="s")); eq = s.cumsum(); pk = eq.cummax(); dd = eq - pk
    eps = []; i = 0; vals = dd.to_numpy(); idx = dd.index
    while i < len(vals):
        if vals[i] < 0:
            j = i
            while j < len(vals) and vals[j] < 0: j += 1
            seg = vals[i:j]; k = i + int(np.argmin(seg)); st = idx[i - 1] if i > 0 else idx[i]
            eps.append((seg.min(), st, idx[k], idx[j] if j < len(vals) else None)); i = j
        else: i += 1
    eps.sort(key=lambda x: x[0])
    f = lambda d: d.strftime("%d.%m.%Y") if d is not None else "ще не повернулось"
    pr(f"  {lab}:")
    for depth, st, bot, rec in eps[:5]:
        pr((f"    падіння ${depth:,.0f}: почалось {f(st)}, найнижче {f(bot)} (через {(bot - st).days} дн), повернулось до попереднього максимуму {f(rec)}" + (f" (ще через {(rec - bot).days} дн)" if rec is not None else "")).replace(",", " "))
    day = s.groupby(s.index.date).sum(); wk = s.resample("W").sum(); mo = s.resample("ME").sum()
    pr(f"    найгірший день ${day.min():+,.0f} ({day.idxmin()}) · найгірший тиждень ${wk.min():+,.0f} ({wk.idxmin().date()}) · найгірший місяць ${mo.min():+,.0f} ({mo.idxmin().strftime('%m.%Y')})".replace(",", " "))
    pr(f"    днів у плюсі {100*(day > 0).mean():.0f}% · тижнів у плюсі {100*(wk > 0).mean():.0f}% · місяців у плюсі {100*(mo > 0).mean():.0f}% · падінь глибше $300: {sum(1 for e in eps if e[0] < -300)}, глибше $600: {sum(1 for e in eps if e[0] < -600)}")
    lose = (df.u.to_numpy() < 0); best = cur = 0
    for x in lose: cur = cur + 1 if x else 0; best = max(best, cur)
    pr(f"    найдовша серія стопів поспіль: {best} угод")

# ---------- РОЗБІР ПАДІНЬ (06.12.2026, власниця: «які сигнали були — лонг чи шорт, з чим пов'язано: розворот, боковик?») ----------
pr("\n=== РОЗБІР 5 НАЙБІЛЬШИХ ПАДІНЬ: що закривалось і що робив біткоїн (набір S3b, $10 на угоду) ===")
def btc_at(ts):
    i = int(np.searchsorted(BT, ts, side="right")) - 1; return BCL[max(i, 0)]
for lab, lo in (("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp()), ("2022-02…2026-11 (без ІНТРАДЕЮ)", None)):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    df = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].sort_values("t_out").reset_index(drop=True)
    eq = df.u.cumsum().to_numpy(); pk = np.maximum.accumulate(eq); dd = eq - pk; eps = []; i = 0
    while i < len(dd):
        if dd[i] < 0:
            j = i
            while j < len(dd) and dd[j] < 0: j += 1
            k = i + int(np.argmin(dd[i:j])); eps.append((dd[k], i, k, j)); i = j
        else: i += 1
    eps.sort(key=lambda x: x[0])
    pr(f"  {lab}:")
    for depth, i0, k, j in eps[:5]:
        t0, t1 = df.t_out.iloc[max(i0 - 1, 0)], df.t_out.iloc[k]; w = df[(df.t_out > t0) & (df.t_out <= t1)]
        b0, b1 = btc_at(t0), btc_at(t1); days = pd.date_range(pd.Timestamp(t0, unit="s").normalize(), pd.Timestamp(t1, unit="s").normalize(), freq="D")
        rg = pd.Series([regime3(d.timestamp() + 86400) for d in days]).value_counts(normalize=True)
        pr(f"    ПАДІННЯ ${depth:,.0f} · {pd.Timestamp(t0, unit='s'):%d.%m.%Y} → {pd.Timestamp(t1, unit='s'):%d.%m.%Y} · біткоїн {b0:,.0f} → {b1:,.0f} ({100*(b1/b0-1):+.0f}%) · ринок: ".replace(",", " ")
           + ", ".join(f"{k_} {100*v:.0f}% днів" for k_, v in rg.items()))
        for (src, side), g in w.groupby(["src", "side"]):
            pr(f"       {src} {'LONG' if side > 0 else 'SHORT'}: {len(g)} угод, ${g.u.sum():+,.0f}, у плюсі {100*(g.u > 0).mean():.0f}%".replace(",", " "))
        bf = df[(df.t_out > t0 - 30 * 86400) & (df.t_out <= t0)]; af = df[(df.t_out > t1) & (df.t_out <= t1 + 30 * 86400)]
        sh = lambda z: f"LONG {len(z[z.side > 0])} (${z[z.side > 0].u.sum():+,.0f}), SHORT {len(z[z.side < 0])} (${z[z.side < 0].u.sum():+,.0f})".replace(",", " ")
        pr(f"       за 30 днів ДО: {sh(bf)} · за 30 днів ПІСЛЯ дна: {sh(af)}")

# ---------- ЧИ МОЖНА ЗМЕНШИТИ ПАДІННЯ (06.12.2026, власниця: «використати це на свою перевагу») ----------
# Записано ДО перегляду результатів цього блоку. Закономірності з розбору: падіння — коли BTC іде боком (57–83% днів), програють і LONG, і SHORT;
# перед падінням один бік багато заробив (+$500…+$1 650 за 30 днів), потім той самий бік програє (розворот/пила).
# Варіанти розміру (ризик $5 замість $10 для нових угод; угоди не пропускаємо): V1 BTC боком (правило Офісу) → $5 для СВІНГу (не перевернутого), ВІДСКОКУ, ІНТРАДЕЮ;
# V2(X) за 30 днів угоди ЦЬОГО Ж боку вже заробили > $X → $5 (X = 300/500/800); V3 за 30 днів угоди цього ж боку < −$300 → $5; V4 увесь рахунок за 30 днів < −$300 → $5; V5 = V1 + V2(500).
# Чесність: дивимось окремо 2022–24 і 2025–26; «КРАЩЕ» = падіння менше і прибуток/падіння вище в ОБОХ періодах.
def sized(df, rule):
    df = df.sort_values("t_in").reset_index(drop=True); cl = df.sort_values("t_out"); to = cl.t_out.to_numpy(); uu = cl.u.to_numpy(); sd_ = cl.side.to_numpy()
    cs_all = np.r_[0, np.cumsum(uu)]; cs_l = np.r_[0, np.cumsum(np.where(sd_ > 0, uu, 0))]; cs_s = np.r_[0, np.cumsum(np.where(sd_ < 0, uu, 0))]
    w = np.ones(len(df))
    for i, r in enumerate(df.itertuples()):
        a = np.searchsorted(to, r.t_in - 30 * 86400, side="right"); b = np.searchsorted(to, r.t_in, side="right")
        side30 = (cs_l if r.side > 0 else cs_s)[b] - (cs_l if r.side > 0 else cs_s)[a]; all30 = cs_all[b] - cs_all[a]
        flat = (r.src in ("СВІНГ", "ВІДСКОК", "ІНТРАДЕЙ")) and not r.flip and regime3(r.t_in) == "боковик"
        half = False
        if rule == "V1": half = flat
        elif rule.startswith("V2"): half = side30 > float(rule[3:])
        elif rule == "V3": half = side30 < -300
        elif rule == "V4": half = all30 < -300
        elif rule == "V5": half = flat or side30 > 500
        w[i] = 0.5 if half else 1.0
    out = df.copy(); out["u"] = df.u.to_numpy() * w; out["w"] = w; return out
def stat(df):
    if not len(df): return None
    o = df.sort_values("t_out"); e = o.u.cumsum().to_numpy(); dd = (e - np.maximum.accumulate(e)).min(); mo = o.u.groupby(pd.to_datetime(o.t_out, unit="s").dt.to_period("M")).sum()
    return dict(tot=o.u.sum(), dd=dd, ratio=o.u.sum() / abs(dd) if dd < 0 else np.inf, wm=mo.min(), half=100 * (1 - o.w.mean()) * 2 if "w" in o else 0)
pr("\n=== ЧИ МОЖНА ЗМЕНШИТИ ПАДІННЯ: менший ризик ($5) у небезпечні періоди (набір S3b) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].copy(); base["w"] = 1.0
    pr(f"  {lab}:")
    rows_ = []
    for rule in ("як є", "V1", "V2 300", "V2 500", "V2 800", "V3", "V4", "V5"):
        z = base if rule == "як є" else sized(base, rule)
        parts = {"усі роки": z, "2022–24": z[pd.to_datetime(z.t_in, unit="s").dt.year <= 2024], "2025–26": z[pd.to_datetime(z.t_in, unit="s").dt.year >= 2025]}
        st = {k: stat(v) for k, v in parts.items()}; rows_.append((rule, st))
    b0 = rows_[0][1]
    for rule, st in rows_:
        ok = rule != "як є" and all(st[k] and b0[k] and st[k]["dd"] > b0[k]["dd"] and st[k]["ratio"] > b0[k]["ratio"] for k in ("2022–24", "2025–26") if b0[k])
        txt = " · ".join(f"{k}: ${v['tot']:+,.0f}, падіння ${v['dd']:,.0f}, приб/пад {v['ratio']:.1f}" for k, v in st.items() if v).replace(",", " ")
        pr(f"    {rule:7s} (на $5 {st['усі роки']['half']:.0f}% угод) · гірший місяць ${st['усі роки']['wm']:+,.0f} · {txt}".replace(",", " ") + ("   <<< КРАЩЕ" if ok else ""))

# ---------- БОКОВИК ДО НАШИХ СИГНАЛІВ (06.12.2026, власниця: «покажи, як вплине, якщо додати боковик, за всі роки — прибуток і просадка») ----------
# Записано ДО запуску. Три «намистинки» (журнал DZ) — лише коли BTC іде боком (правило btc_flat30 на вчорашньому закритті), денні свічки монет СВІНГу, вихід на 4-год, ризик $10:
#  SQZ «стиск → вихід»; BOX3 «вихід з каналу на 3-й і далі спробі»; BOXF «вихід після хибного виносу з іншого боку». Стоп — середина каналу, ціль — висота каналу, до 20 днів.
HB_SB = 120; HB_BB = 720
def side_beads():
    rows = []
    for s, (t4, H4, L4, C4) in B4.items():
        if s == "BTCUSDT": continue
        d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": H4, "l": L4, "c": C4}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        ix = d.index.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c = d.c.to_numpy()
        def add(kind, q, sd, e, slv, tpv):
            if not flat30(int(ix[q]) - 1): return
            rp = abs(e - slv) / e
            if rp < 0.003 or sd * (e - slv) <= 0 or sd * (tpv - e) <= 0: return
            j0 = int(np.searchsorted(t4, (int(ix[q]) + 1) * 86400))
            if j0 >= len(C4) - 2: return
            Rv, how, jx = walk2(H4, L4, C4, j0, HB_SB, sd, e, slv, tpv)
            rows.append(dict(src="БОКОВИК", kind=kind, rp=rp, t_in=(int(ix[q]) + 1) * 86400, t_out=t4[jx] + 14400, side=sd, u=10 * (Rv - cost(how, rp)), flip=False, dow=pd.Timestamp((int(ix[q]) + 1) * 86400, unit="s").day_of_week, reg="боковик", pocket=False))
        # SQZ
        mb = pd.Series(c).rolling(20).mean(); sb = pd.Series(c).rolling(20).std(); bw = (4 * sb / mb).to_numpy(); q10 = pd.Series(bw).rolling(180, min_periods=120).quantile(0.10).to_numpy()
        hi20 = pd.Series(h).rolling(20).max().shift(1).to_numpy(); lo20 = pd.Series(l).rolling(20).min().shift(1).to_numpy(); last = -99
        for k in range(200, len(c) - 2):
            if not (bw[k] <= q10[k]) or k <= last: continue
            for q in range(k + 1, min(len(c) - 1, k + 11)):
                sd = 1 if c[q] > hi20[q] else (-1 if c[q] < lo20[q] else 0)
                if not sd: continue
                add("SQZ стиск → вихід", q, sd, c[q], (hi20[q] + lo20[q]) / 2, c[q] + sd * (hi20[q] - lo20[q])); last = q + 10; break
        # BOX3 / BOXF
        k = 31
        while k < len(c) - 5:
            top = h[k - 30:k].max(); bot = l[k - 30:k].min(); w = top - bot
            ok = bot > 0 and 0.08 <= top / bot - 1 <= 0.35 and bot < c[k - 1] < top
            if ok:
                ut = np.where(h[k - 30:k] >= top - 0.15 * w)[0]; ub = np.where(l[k - 30:k] <= bot + 0.15 * w)[0]
                ok = len(ut) >= 2 and len(ub) >= 2 and ut[-1] - ut[0] >= 5 and ub[-1] - ub[0] >= 5
            if not ok: k += 1; continue
            mid = (top + bot) / 2; end = min(len(c) - 1, k + 60); j = k; att = 0; last_false = 0
            while j <= end:
                sd = 1 if c[j] > top else (-1 if c[j] < bot else 0)
                if sd:
                    att += 1; tpv = top + w if sd > 0 else bot - w
                    if last_false and last_false != sd: add("BOXF вихід після хибного з іншого боку", j, sd, c[j], mid, tpv)
                    elif att >= 3: add("BOX3 вихід на 3-й+ спробі", j, sd, c[j], mid, tpv)
                    back = next((q for q in range(j + 1, min(len(c), j + 4)) if bot <= c[q] <= top), None)
                    if back is not None: last_false = sd; j = back + 1; continue
                    break
                j += 1
            k = max(j, k) + 1
    return pd.DataFrame(rows)
SB = side_beads()
pr("\n=== БОКОВИК ДО НАШИХ СИГНАЛІВ (лише коли BTC іде боком) ===")
for kd, g in SB.groupby("kind"): pr(f"  {kd}: {len(g)} угод · ${g.u.mean():+.2f} на угоду · у плюсі {100*(g.u > 0).mean():.0f}% · разом ${g.u.sum():+,.0f} · по роках ".replace(",", " ") + " ".join(f"{y}:{v:+.0f}" for y, v in g.groupby(pd.to_datetime(g.t_in, unit='s').dt.year).u.sum().items()))
def fmt2(df, lo=None):
    o = df.sort_values("t_out"); e = o.u.cumsum().to_numpy(); dd = (e - np.maximum.accumulate(e)).min(); mo = o.u.groupby(pd.to_datetime(o.t_out, unit="s").dt.to_period("M")).sum()
    yr_ = o.u.groupby(pd.to_datetime(o.t_out, unit="s").dt.year).sum()
    return (f"УСЬОГО ${o.u.sum():+,.0f} · падіння ${dd:,.0f} · найгірший місяць ${mo.min():+,.0f} · місяців у плюсі {100*(mo > 0).mean():.0f}% · угод {len(o)} · у плюсі {100*(o.u > 0).mean():.0f}%\n        по роках "
            + " ".join(f"{y}:{v:+,.0f}" for y, v in yr_.items())).replace(",", " ")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"]
    sb = SB if lo is None else SB[SB.t_in >= lo]; sb = sb[(sb.t_in >= D.t_in.min()) & (sb.t_in <= D.t_in.max())]
    pr(f"  {lab}:")
    pr(f"    наші сигнали (набір S3b): {fmt2(base)}")
    for nm, add_ in (("+ SQZ", sb[sb.kind.str.startswith("SQZ")]), ("+ BOX3", sb[sb.kind.str.startswith("BOX3")]), ("+ BOXF", sb[sb.kind.str.startswith("BOXF")]), ("+ УСІ ТРИ (БОКОВИК)", sb)):
        pr(f"    {nm}: {fmt2(pd.concat([base, add_], ignore_index=True))}")
    fl = base[[regime3(t) == "боковик" for t in base.t_in]]
    fl = fl.assign(nm=[f"{r.src}{' 🔄 перевернутий' if r.flip else ''}{(' ' + str(r.sig)) if r.src == 'СВІНГ' and isinstance(r.sig, str) else ''} {'LONG' if r.side > 0 else 'SHORT'}" for r in fl.itertuples()])
    pr("    наші сигнали ЛИШЕ в дні, коли BTC іде боком:")
    for k, g in sorted(fl.groupby("nm"), key=lambda x: -x[1].u.mean()):
        if len(g) >= 15: pr(f"       {k}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100*(g.u > 0).mean():.0f}% · 2022–24 ${g[pd.to_datetime(g.t_in, unit='s').dt.year <= 2024].u.mean():+.2f} / 2025–26 ${g[pd.to_datetime(g.t_in, unit='s').dt.year >= 2025].u.mean():+.2f}")

# ---------- НАМИСТИНКА: прибрати слабкі СВІНГи в боковику (06.12.2026) ----------
# Записано ДО запуску. З попереднього прогону: у боковику СВІНГ boll LONG мінус і в 2022–24, і в 2025–26 (стабільно);
# boll SHORT і rsi2 SHORT — нестабільно. Тому перевіряємо варіанти й окремо дивимось 2025–26 (дані, на яких правило не вибиралось).
pr("\n=== НАМИСТИНКА: ПРИБРАТИ СЛАБКІ СВІНГи, КОЛИ BTC ІДЕ БОКОМ ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].reset_index(drop=True)
    sb = SB if lo is None else SB[SB.t_in >= lo]; sb = sb[(sb.t_in >= D.t_in.min()) & (sb.t_in <= D.t_in.max())]
    isfl = np.array([regime3(t) == "боковик" for t in base.t_in]); sw = (base.src == "СВІНГ") & ~base.flip.astype(bool)
    sig = base.sig.astype(str)
    V = [("наші сигнали (S3b)", base),
         ("без boll LONG у боковику", base[~(isfl & sw & (sig == "boll") & (base.side > 0))]),
         ("без усіх boll у боковику", base[~(isfl & sw & (sig == "boll"))]),
         ("без boll + rsi2 SHORT у боковику", base[~(isfl & sw & ((sig == "boll") | ((sig == "rsi2") & (base.side < 0))))])]
    V.append(("без усіх boll у боковику + BOXF", pd.concat([V[2][1], sb[sb.kind.str.startswith("BOXF")]], ignore_index=True)))
    V.append(("без усіх boll у боковику + BOX3 + BOXF", pd.concat([V[2][1], sb[sb.kind.str.startswith("BOX")]], ignore_index=True)))
    pr(f"  {lab}:")
    for nm, d_ in V:
        late = d_[d_.t_in >= pd.Timestamp("2025-01-01").timestamp()]
        pr(f"    {nm}: {fmt2(d_)}\n        лише 2025–26: ${late.u.sum():+,.0f}".replace(",", " "))

# ---------- РОЗБІР НАЙГІРШИХ МІСЯЦІВ (06.12.2026, власниця: «чому найгірший місяць −434 не змінюється? що там відбувається, яка закономірність») ----------
pr("\n=== РОЗБІР НАЙГІРШИХ МІСЯЦІВ (набір S3b, $10 на угоду, місяць — за датою закриття) ===")
BDc = BD.copy()
def btc_month(p):
    d0 = int(pd.Timestamp(p.start_time).timestamp() // 86400); d1 = int(pd.Timestamp(p.end_time).timestamp() // 86400)
    s_ = BDc[(BDc.index >= d0 - 1) & (BDc.index <= d1)]
    return 100 * (s_.iloc[-1] / s_.iloc[0] - 1) if len(s_) > 1 else float("nan")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].copy()
    base["m"] = pd.to_datetime(base.t_out, unit="s").dt.to_period("M")
    base["nm"] = [f"{r.src}{' 🔄' if r.flip else ''}{(' ' + str(r.sig)) if r.src == 'СВІНГ' and isinstance(r.sig, str) else ''} {'LONG' if r.side > 0 else 'SHORT'}" for r in base.itertuples()]
    base["rg"] = [regime3(t) for t in base.t_in]
    mo = base.groupby("m").u.sum().sort_values()
    pr(f"  {lab}: 5 найгірших місяців: " + " · ".join(f"{p}: ${v:+,.0f}".replace(",", " ") for p, v in mo.head(5).items()))
    for p, v in mo.head(3).items():
        g = base[base.m == p]
        pr(f"   ▶ {p}: ${v:+,.0f} · угод {len(g)} · у плюсі {100*(g.u > 0).mean():.0f}% · BTC за місяць {btc_month(p):+.1f}% · LONG ${g[g.side > 0].u.sum():+,.0f} ({(g.side > 0).sum()}) · SHORT ${g[g.side < 0].u.sum():+,.0f} ({(g.side < 0).sum()})".replace(",", " "))
        pr("      ринок при вході: " + " · ".join(f"{k} {n} угод ${g[g.rg == k].u.sum():+.0f}" for k, n in g.rg.value_counts().items()))
        pr("      по сигналах: " + " · ".join(f"{k}: ${s_.sum():+.0f} ({len(s_)})" for k, s_ in sorted(g.groupby("nm").u, key=lambda x: x[1].sum())[:6]))
        wk = g.groupby(pd.to_datetime(g.t_out, unit="s").dt.to_period("W")).u.sum()
        pr("      по тижнях: " + " · ".join(f"{str(w.start_time)[:10]} ${x:+.0f}" for w, x in wk.items()))
        dd = g.groupby(pd.to_datetime(g.t_out, unit="s").dt.date).u.agg(["sum", "size"]).sort_values("sum").head(3)
        pr("      найгірші дні: " + " · ".join(f"{d} ${r['sum']:+.0f} ({int(r['size'])} угод)" for d, r in dd.iterrows()))
        ent = g.groupby(pd.to_datetime(g.t_in, unit="s").dt.to_period("M")).u.sum()
        pr("      коли відкривали ці угоди: " + " · ".join(f"{k} ${x:+.0f}" for k, x in ent.items()))

# ---------- НАМИСТИНКА: ДОТИКИ ДО МЕЖ БОКОВИКА НА 1 ГОДИНІ (06.12.2026, власниця: «у боковику перейти на менший таймфрейм, дотики до меж, 4-й раз не входити») ----------
# Записано ДО запуску. ЗОВНІШНЄ (range trading, mean reversion). Лише коли BTC іде боком (btc_flat30 на вчорашньому закритті).
# Коробка монети — як у BOX: 30 денних свічок до сьогодні, ширина 8–35%, по 2+ дотики знизу і зверху з розривом 5+ днів, вчорашнє закриття всередині.
# Вхід на 1 год: свічка торкнулась нижніх 10% коробки і закрилась над дном → LONG (дзеркально SHORT біля стелі).
# Стоп: 10% ширини за межею. Ціль А: середина коробки; ціль Б: протилежні 10%. До 5 діб. Одна угода на монету в один бік.
# Номер дотику: скільки окремих дотиків цієї межі за 30 днів (кластери з розривом 3+ дні) + цей. Перевіряємо ідею «на 4-му разі не входити».
def range_touch():
    rows = []
    for s, a in H1.items():
        if s == "BTCUSDT" or s not in B4: continue
        t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
        dd_ = pd.DataFrame({"d": (t // 86400).astype(int), "h": h, "l": l, "c": c}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        ix = dd_.index.to_numpy(); dh = dd_.h.to_numpy(); dl = dd_.l.to_numpy(); dc = dd_.c.to_numpy()
        hday = (t // 86400).astype(int); busy = {1: 0.0, -1: 0.0}
        for k in range(31, len(ix)):
            if not flat30(int(ix[k]) - 1): continue
            top = dh[k - 30:k].max(); bot = dl[k - 30:k].min(); w = top - bot
            if not (bot > 0 and 0.08 <= top / bot - 1 <= 0.35 and bot < dc[k - 1] < top): continue
            ut = np.where(dh[k - 30:k] >= top - 0.15 * w)[0]; ub = np.where(dl[k - 30:k] <= bot + 0.15 * w)[0]
            if not (len(ut) >= 2 and len(ub) >= 2 and ut[-1] - ut[0] >= 5 and ub[-1] - ub[0] >= 5): continue
            nt = 1 + int((np.diff(ut) >= 3).sum()); nb = 1 + int((np.diff(ub) >= 3).sum())
            i0 = int(np.searchsorted(hday, ix[k])); i1 = int(np.searchsorted(hday, ix[k] + 1))
            for i in range(i0, min(i1, len(c) - 2)):
                for sd in (1, -1):
                    if t[i] < busy[sd]: continue
                    if sd > 0 and l[i] <= bot + 0.10 * w and c[i] > bot: e = c[i]; slv = bot - 0.10 * w; tA = (top + bot) / 2; tB = top - 0.10 * w; n_ = nb + 1
                    elif sd < 0 and h[i] >= top - 0.10 * w and c[i] < top: e = c[i]; slv = top + 0.10 * w; tA = (top + bot) / 2; tB = bot + 0.10 * w; n_ = nt + 1
                    else: continue
                    rp = abs(e - slv) / e
                    if rp < 0.003 or sd * (tA - e) <= 0: continue
                    for tg, tpv in (("A", tA), ("B", tB)):
                        Rv, how, jx = walk2(h, l, c, i + 1, 120, sd, e, slv, tpv)
                        rows.append(dict(src="БОКОВИК", kind=f"RT{tg}", touch=min(n_, 5), t_in=t[i] + 3600, t_out=t[jx] + 3600, side=sd, u=10 * (Rv - cost(how, rp)), flip=False, dow=pd.Timestamp(t[i], unit="s").day_of_week, reg="боковик", pocket=False))
                        if tg == "A": tA_out = t[jx] + 3600
                    busy[sd] = tA_out
    return pd.DataFrame(rows)
RT = range_touch()
pr("\n=== НАМИСТИНКА: ДОТИКИ ДО МЕЖ БОКОВИКА (1 год, лише коли BTC іде боком) ===")
if len(RT):
    yr = lambda g: " ".join(f"{y}:{v:+.0f}" for y, v in g.groupby(pd.to_datetime(g.t_in, unit='s').dt.year).u.sum().items())
    for tg, nm in (("RTA", "ціль — середина коробки"), ("RTB", "ціль — протилежна межа")):
        g0 = RT[RT.kind == tg]
        pr(f"  {nm}: {len(g0)} угод · ${g0.u.mean():+.2f}/угоду · у плюсі {100*(g0.u > 0).mean():.0f}% · разом ${g0.u.sum():+,.0f} · по роках {yr(g0)}".replace(",", " "))
        for sd in (1, -1):
            g = g0[g0.side == sd]
            if len(g): pr(f"     {'LONG від дна' if sd > 0 else 'SHORT від стелі'}: {len(g)} · ${g.u.mean():+.2f} · у плюсі {100*(g.u > 0).mean():.0f}% · 2022–24 ${g[pd.to_datetime(g.t_in, unit='s').dt.year <= 2024].u.mean():+.2f} / 2025–26 ${g[pd.to_datetime(g.t_in, unit='s').dt.year >= 2025].u.mean():+.2f}")
        pr("     за номером дотику: " + " · ".join(f"{'5+' if k == 5 else k}-й: {len(g)} угод ${g.u.mean():+.2f} ({100*(g.u > 0).mean():.0f}% у плюсі)" for k, g in g0.groupby("touch")))
    for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
        D = ALL if lo is None else ALL[ALL.t_in >= lo]
        if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
        base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].reset_index(drop=True)
        isfl = np.array([regime3(t) == "боковик" for t in base.t_in]); best = base[~(isfl & (base.src == "СВІНГ") & ~base.flip.astype(bool) & (base.sig.astype(str) == "boll"))]
        sb = SB[(SB.t_in >= D.t_in.min()) & (SB.t_in <= D.t_in.max())]; best = pd.concat([best, sb[sb.kind.str.startswith("BOXF")]], ignore_index=True)
        rt = RT[(RT.t_in >= D.t_in.min()) & (RT.t_in <= D.t_in.max())]
        pr(f"  {lab}:")
        for nm, d_ in (("наші сигнали (S3b)", base), ("кращий набір (без boll у боковику + BOXF)", best),
                       ("кращий + дотики (ціль середина)", pd.concat([best, rt[rt.kind == "RTA"]], ignore_index=True)),
                       ("кращий + дотики (ціль середина), без 4-го+ дотику", pd.concat([best, rt[(rt.kind == "RTA") & (rt.touch < 4)]], ignore_index=True)),
                       ("кращий + дотики (ціль протилежна межа)", pd.concat([best, rt[rt.kind == "RTB"]], ignore_index=True))):
            late = d_[d_.t_in >= pd.Timestamp("2025-01-01").timestamp()]
            pr(f"    {nm}: {fmt2(d_)}\n        лише 2025–26: ${late.u.sum():+,.0f}".replace(",", " "))

# ---------- НАМИСТИНКА: ЗАХИСТ ВІД НАЙГІРШИХ МІСЯЦІВ (06.12.2026) ----------
# Записано ДО запуску. Розбір v9: найгірші місяці (2026-07, 2026-04, 2025-08) — серії стопів SHORT, коли BTC «у боковику» почав рости (+7%, +12%),
# і дні з 10–16 стопами разом. Перевіряємо два гальма (кожне окремо і разом), поверх кращого набору (без boll у боковику + BOXF):
#  G1 «BTC вийшов з боковику»: BTC у боковику (btc_flat30) і вчорашнє закриття вище максимуму 20 попередніх закриттів (або нижче мінімуму) —
#     5 днів після цього не беремо нові угоди ПРОТИ виходу (вийшов угору → без SHORT; униз → без LONG).
#  G2 «серія стопів»: якщо за останні 48 год закрилось 5+ мінусових угод в один бік — 72 год не беремо нові угоди в цей бік
#     (рахуємо за угодами набору, наближено). Дивимось і 2025–26 окремо.
BCl = BD.sort_index(); BH20 = BCl.rolling(20).max().shift(1); BL20 = BCl.rolling(20).min().shift(1)
def btc_exit(d):
    for q in range(d - 4, d + 1):
        if q not in BCl.index or pd.isna(BH20.get(q, np.nan)) or not flat30(q): continue
        if BCl.loc[q] > BH20.loc[q]: return 1
        if BCl.loc[q] < BL20.loc[q]: return -1
    return 0
def g1(df):
    ex = np.array([btc_exit(int(t // 86400) - 1) for t in df.t_in]); return df[~(ex * df.side.to_numpy() < 0)]
def g2(df):
    keep = np.ones(len(df), bool); df = df.reset_index(drop=True)
    for sd in (1, -1):
        lo_ = np.sort(df[(df.side == sd) & (df.u < 0)].t_out.to_numpy())
        for i, r in enumerate(df.itertuples()):
            if r.side != sd: continue
            a_ = np.searchsorted(lo_, r.t_in - 72 * 3600); b_ = np.searchsorted(lo_, r.t_in)
            w_ = lo_[a_:b_]
            if len(w_) >= 5 and any(np.searchsorted(w_, x) - np.searchsorted(w_, x - 48 * 3600) >= 5 for x in w_): keep[i] = False
    return df[keep]
pr("\n=== НАМИСТИНКА: ГАЛЬМА ДЛЯ НАЙГІРШИХ МІСЯЦІВ (поверх кращого набору) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].reset_index(drop=True)
    isfl = np.array([regime3(t) == "боковик" for t in base.t_in]); best = base[~(isfl & (base.src == "СВІНГ") & ~base.flip.astype(bool) & (base.sig.astype(str) == "boll"))]
    sb = SB[(SB.t_in >= D.t_in.min()) & (SB.t_in <= D.t_in.max())]; best = pd.concat([best, sb[sb.kind.str.startswith("BOXF")]], ignore_index=True).sort_values("t_in").reset_index(drop=True)
    pr(f"  {lab}:")
    for nm, d_ in (("кращий набір", best), ("+ G1 BTC вийшов з боковику", g1(best)), ("+ G2 серія стопів", g2(best)), ("+ G1 + G2", g2(g1(best)))):
        late = d_[d_.t_in >= pd.Timestamp("2025-01-01").timestamp()]; mo = d_.groupby(pd.to_datetime(d_.t_out, unit="s").dt.to_period("M")).u.sum().sort_values()
        pr(f"    {nm}: {fmt2(d_)}\n        лише 2025–26: ${late.u.sum():+,.0f} · 3 найгірші місяці: ".replace(",", " ") + " · ".join(f"{p} ${v:+.0f}" for p, v in mo.head(3).items()))

# ---------- НАМИСТИНКА: ВЕЛИКИЙ ПРЯМОКУТНИК (06.12.2026, скриншоти власниці: Viktor Trade — WTRG, EURUSD, CADCHF, BTC) ----------
# Джерело: скриншоти каналу (прямокутник місяцями, багато дотиків стелі → пробій; «другий вхід» — повернення до пробитого рівня;
# EURUSD — нижчі вершини всередині (трикутник) → пробій униз). Пороги на скриншотах НЕ ПІДТВЕРДЖЕНО → наші числа = ГІПОТЕЗА, записано ДО запуску:
#  коробка: L = 60 / 120 / 250 денних свічок до вчора, ширина 10–60%, 3+ окремі дотики стелі і 2+ дна (зона 10% ширини, розрив 5+ днів), вчорашнє закриття всередині.
#  E1 «пробій»: закриття дня за межею → вхід на закритті; стоп — чверть коробки всередину; ціль — висота коробки; до 120 днів (на 4 год).
#  E2 «другий вхід»: після пробою протягом 20 днів ціна повертається до рівня (мін ≤ рівень + 5% ширини) і закривається за ним → вхід; стоп і ціль ті самі.
#  «Тиск» (трикутник): нахил денних макс і мін за останні 40 днів коробки; вершини падають, а дно рівне → тиск униз (дзеркально вгору).
#  Усі режими ринку (окремо показуємо боковик BTC). Одна угода на коробку в кожному типі входу.
def big_box():
    rows = []
    for s, (t4, H4, L4, C4) in B4.items():
        if s == "BTCUSDT": continue
        d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": H4, "l": L4, "c": C4}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        ix = d.index.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c = d.c.to_numpy()
        for L in (60, 120, 250):
            k = L + 1; done_until = -1
            while k < len(c) - 2:
                top = h[k - L:k].max(); bot = l[k - L:k].min(); w = top - bot
                ok = bot > 0 and 0.10 <= top / bot - 1 <= 0.60 and bot < c[k - 1] < top and k > done_until
                if ok:
                    ut = np.where(h[k - L:k] >= top - 0.10 * w)[0]; ub = np.where(l[k - L:k] <= bot + 0.10 * w)[0]
                    nt = 1 + int((np.diff(ut) >= 5).sum()) if len(ut) else 0; nb = 1 + int((np.diff(ub) >= 5).sum()) if len(ub) else 0
                    ok = nt >= 3 and nb >= 2
                if not ok or not (c[k] > top or c[k] < bot): k += 1; continue
                sd = 1 if c[k] > top else -1; lvl = top if sd > 0 else bot
                xs = np.arange(40); hs = np.polyfit(xs, h[k - 40:k], 1)[0] / w * 40; ls = np.polyfit(xs, l[k - 40:k], 1)[0] / w * 40
                press = -1 if (hs < -0.15 and abs(ls) < abs(hs) / 2) else (1 if (ls > 0.15 and abs(hs) < ls / 2) else 0)
                tag = "за тиском" if press == sd else ("проти тиску" if press == -sd else "без тиску")
                def go(kind, q, e):
                    slv = lvl - sd * 0.25 * w; tpv = lvl + sd * w; rp = abs(e - slv) / e
                    if rp < 0.003 or sd * (e - slv) <= 0 or sd * (tpv - e) <= 0: return
                    j0 = int(np.searchsorted(t4, (int(ix[q]) + 1) * 86400))
                    if j0 >= len(C4) - 2: return
                    Rv, how, jx = walk2(H4, L4, C4, j0, HB_BB, sd, e, slv, tpv)
                    tin = (int(ix[q]) + 1) * 86400
                    rows.append(dict(src="ПРЯМОКУТНИК", kind=kind, L=L, rp=rp, tag=tag, touches=nt, t_in=tin, t_out=t4[jx] + 14400, side=sd, u=10 * (Rv - cost(how, rp)), flip=False, dow=pd.Timestamp(tin, unit="s").day_of_week, reg=regime3(tin), pocket=False))
                go("E1", k, c[k])
                for q in range(k + 1, min(len(c) - 1, k + 21)):
                    if sd * (c[q] - (lvl - sd * 0.25 * w)) <= 0: break
                    if (l[q] <= lvl + 0.05 * w if sd > 0 else h[q] >= lvl - 0.05 * w) and sd * (c[q] - lvl) > 0: go("E2", q, c[q]); break
                done_until = k + L // 2; k += 1
    return pd.DataFrame(rows)
BB = big_box()
pr("\n=== НАМИСТИНКА: ВЕЛИКИЙ ПРЯМОКУТНИК (як на скриншотах Viktor Trade) ===")
if len(BB):
    yrs = lambda g: " ".join(f"{y}:{v:+.0f}" for y, v in g.groupby(pd.to_datetime(g.t_in, unit='s').dt.year).u.sum().items())
    st = lambda g: f"{len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100*(g.u > 0).mean():.0f}% · разом ${g.u.sum():+,.0f}".replace(",", " ")
    for kd, nm in (("E1", "вхід на пробої"), ("E2", "другий вхід (повернення до рівня)")):
        g0 = BB[BB.kind == kd]; pr(f"  {nm}: {st(g0)} · по роках {yrs(g0)}")
        for L, g in g0.groupby("L"): pr(f"     коробка {L} днів: {st(g)}")
        for sd in (1, -1):
            g = g0[g0.side == sd]
            if len(g): pr(f"     {'вгору LONG' if sd > 0 else 'вниз SHORT'}: {st(g)} · 2022–24 ${g[pd.to_datetime(g.t_in, unit='s').dt.year <= 2024].u.mean():+.2f} / 2025–26 ${g[pd.to_datetime(g.t_in, unit='s').dt.year >= 2025].u.mean():+.2f}")
        pr("     тиск (трикутник): " + " · ".join(f"{k}: {st(g)}" for k, g in g0.groupby("tag")))
        pr("     ринок BTC: " + " · ".join(f"{k}: {st(g)}" for k, g in g0.groupby("reg")))
        pr("     дотиків стелі: " + " · ".join(f"{k if k < 6 else '6+'}: {st(g)}" for k, g in g0.assign(tc=g0.touches.clip(upper=6)).groupby("tc")).replace("k", "k"))
    for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
        D = ALL if lo is None else ALL[ALL.t_in >= lo]
        if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
        base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].reset_index(drop=True)
        isfl = np.array([regime3(t) == "боковик" for t in base.t_in]); best = base[~(isfl & (base.src == "СВІНГ") & ~base.flip.astype(bool) & (base.sig.astype(str) == "boll"))]
        sb = SB[(SB.t_in >= D.t_in.min()) & (SB.t_in <= D.t_in.max())]; best = pd.concat([best, sb[sb.kind.str.startswith("BOXF")]], ignore_index=True)
        bb = BB[(BB.t_in >= D.t_in.min()) & (BB.t_in <= D.t_in.max())]
        pr(f"  {lab}:")
        for nm, d_ in (("кращий набір", best), ("+ пробій (E1)", pd.concat([best, bb[bb.kind == "E1"]], ignore_index=True)),
                       ("+ другий вхід (E2)", pd.concat([best, bb[bb.kind == "E2"]], ignore_index=True)), ("+ E1 + E2", pd.concat([best, bb], ignore_index=True))):
            late = d_[d_.t_in >= pd.Timestamp("2025-01-01").timestamp()]
            pr(f"    {nm}: {fmt2(d_)}\n        лише 2025–26: ${late.u.sum():+,.0f}".replace(",", " "))

# ---------- ЧИ МОЖНА ЗАЗДАЛЕГІДЬ ПОБАЧИТИ, ЩО BTC ВИХОДИТЬ З БОКОВИКУ (06.12.2026, власниця: «офіс має бачити, що він уже виходить») ----------
# Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА. Для кожного дня, коли BTC «у боковику» (btc_flat30), рахуємо прикмети на вчорашньому закритті:
#  П1 де ціна в 20-денному коридорі: біля дна (<20%), середина, біля стелі (>80%);
#  П2 стиск: ширина Боллінджера 20 у нижніх 20% за 180 днів;
#  П3 «сходинки»: за 10 днів мінімуми ростуть, а максимуми майже рівні (тиск угору) або дзеркально (тиск униз);
#  П4 серія: 3+ зелені / 3+ червоні дні поспіль.
# Що далі (10 днів): «вийшов угору» = +5% раніше ніж −5%, «вниз» — навпаки, інакше «лишився».
# І головне: скільки заробляли наші угоди SHORT і LONG, відкриті в боковику, при кожній прикметі ($ на угоду, 2022–24 / 2025–26).
bt4, bh4, bl4, bc4 = B4["BTCUSDT"]
BDD = pd.DataFrame({"d": (bt4 // 86400).astype(int), "h": bh4, "l": bl4, "c": bc4}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
_c = BDD.c; _h20 = BDD.h.rolling(20).max(); _l20 = BDD.l.rolling(20).min(); _m = _c.rolling(20).mean(); _bw = 4 * _c.rolling(20).std() / _m
_bq = _bw.rolling(180, min_periods=120).quantile(0.20); _up = (_c > _c.shift(1)).astype(int); _dn = (_c < _c.shift(1)).astype(int)
_g3 = _up.rolling(3).sum() == 3; _r3 = _dn.rolling(3).sum() == 3
def _slope(x): return np.polyfit(np.arange(len(x)), x, 1)[0]
_ls = BDD.l.rolling(10).apply(_slope, raw=True) / _c * 10; _hs = BDD.h.rolling(10).apply(_slope, raw=True) / _c * 10
def signs(d):
    if d not in BDD.index or pd.isna(_bq.get(d, np.nan)): return None
    p = (_c[d] - _l20[d]) / max(_h20[d] - _l20[d], 1e-9)
    st = "тиск угору" if (_ls[d] > 0.02 and abs(_hs[d]) < _ls[d] / 2) else ("тиск униз" if (_hs[d] < -0.02 and abs(_ls[d]) < abs(_hs[d]) / 2) else "без тиску")
    return {"П1 коридор": "біля стелі" if p > 0.8 else ("біля дна" if p < 0.2 else "середина"), "П2 стиск": "стиск" if _bw[d] <= _bq[d] else "без стиску",
            "П3 сходинки": st, "П4 серія": "3+ зелені" if _g3[d] else ("3+ червоні" if _r3[d] else "без серії")}
pr("\n=== ЧИ ВИДНО ЗАЗДАЛЕГІДЬ, ЩО BTC ВИХОДИТЬ З БОКОВИКУ ===")
cc = _c.to_numpy(); ixd = BDD.index.to_numpy(); ev = []
for q in range(len(ixd) - 11):
    d = int(ixd[q])
    if not flat30(d): continue
    s_ = signs(d)
    if s_ is None: continue
    out = "лишився"
    for j in range(q + 1, q + 11):
        r = cc[j] / cc[q] - 1
        if r >= 0.05: out = "вгору"; break
        if r <= -0.05: out = "вниз"; break
    ev.append(dict(d=d, out=out, yr=pd.Timestamp(d * 86400, unit="s").year, **s_))
EV = pd.DataFrame(ev)
if len(EV):
    vc = lambda g: f"{len(g)} днів: вгору {100*(g.out == 'вгору').mean():.0f}% · вниз {100*(g.out == 'вниз').mean():.0f}% · лишився {100*(g.out == 'лишився').mean():.0f}%"
    pr(f"  усі дні боковику: {vc(EV)}")
    for f in ("П1 коридор", "П2 стиск", "П3 сходинки", "П4 серія"):
        for k, g in EV.groupby(f): pr(f"   {f} = {k}: {vc(g)} │ 2022–24: {vc(g[g.yr <= 2024])} │ 2025–26: {vc(g[g.yr >= 2025])}")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].reset_index(drop=True)
    fl = base[[regime3(t) == "боковик" for t in base.t_in]].copy()
    S_ = [signs(int(t // 86400) - 1) for t in fl.t_in]; fl = fl[[s is not None for s in S_]]; S_ = [s for s in S_ if s is not None]
    for f in ("П1 коридор", "П2 стиск", "П3 сходинки", "П4 серія"): fl[f] = [s[f] for s in S_]
    fl["late"] = fl.t_in >= pd.Timestamp("2025-01-01").timestamp()
    pr(f"  {lab}: наші угоди, відкриті в боковику BTC — $ на угоду при кожній прикметі:")
    for sd in (-1, 1):
        g0 = fl[fl.side == sd]
        pr(f"   {'SHORT' if sd < 0 else 'LONG'} (усього {len(g0)}, ${g0.u.mean():+.2f}):")
        for f in ("П1 коридор", "П2 стиск", "П3 сходинки", "П4 серія"):
            pr(f"     {f}: " + " · ".join(f"{k} {len(g)} угод ${g.u.mean():+.2f} [{g[~g.late].u.mean():+.2f} / {g[g.late].u.mean():+.2f}]" for k, g in g0.groupby(f)))

# ---------- НАМИСТИНКА: ПРИКМЕТИ ВИХОДУ → НЕ НАДСИЛАТИ (06.12.2026) ----------
# Записано ДО запуску, з прогону v12 (знайдено на тих самих даних → чесність перевіряємо 2025–26 окремо; правило мале — ГІПОТЕЗА):
#  R1: BTC у боковику і «сходинки угору» (мінімуми ростуть, стеля рівна) → SHORT не надсилати. (SHORT −$2.54: 2022–24 −0.61, 2025–26 −6.89; BTC далі вгору 46% / вниз 19%)
#  R2: BTC у боковику і біля дна свого 20-денного коридору → СВІНГ/ВІДСКОК/ПОВТОР не надсилати (ІНТРАДЕЙ лишаємо: у нього там плюс).
#  R3: R1 + «сходинки униз» → LONG не надсилати (дзеркально).
pr("\n=== НАМИСТИНКА: ПРИКМЕТИ ВИХОДУ З БОКОВИКУ → НЕ НАДСИЛАТИ ===")
def tagsig(df):
    S_ = [signs(int(t // 86400) - 1) if regime3(t) == "боковик" else None for t in df.t_in]
    return np.array([s["П3 сходинки"] if s else "" for s in S_]), np.array([s["П1 коридор"] if s else "" for s in S_])
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].reset_index(drop=True)
    isfl = np.array([regime3(t) == "боковик" for t in base.t_in]); best = base[~(isfl & (base.src == "СВІНГ") & ~base.flip.astype(bool) & (base.sig.astype(str) == "boll"))]
    sb = SB[(SB.t_in >= D.t_in.min()) & (SB.t_in <= D.t_in.max())]; best = pd.concat([best, sb[sb.kind.str.startswith("BOXF")]], ignore_index=True).reset_index(drop=True)
    st3, p1 = tagsig(best); sd_ = best.side.to_numpy(); nontd = (best.src != "ІНТРАДЕЙ").to_numpy()
    r1 = (st3 == "тиск угору") & (sd_ < 0); r2 = (p1 == "біля дна") & nontd; r3 = r1 | ((st3 == "тиск униз") & (sd_ > 0))
    pr(f"  {lab}:")
    for nm, m in (("кращий набір", np.zeros(len(best), bool)), ("R1 без SHORT при «сходинках угору»", r1), ("R2 без сигналів біля дна коридору BTC", r2),
                  ("R3 сходинки в обидва боки", r3), ("R1 + R2", r1 | r2)):
        d_ = best[~m]; late = d_[d_.t_in >= pd.Timestamp("2025-01-01").timestamp()]; mo = d_.groupby(pd.to_datetime(d_.t_out, unit="s").dt.to_period("M")).u.sum().sort_values()
        pr(f"    {nm} (прибрано {int(m.sum())}): {fmt2(d_)}\n        лише 2025–26: ${late.u.sum():+,.0f} · 3 найгірші місяці: ".replace(",", " ") + " · ".join(f"{p} ${v:+.0f}" for p, v in mo.head(3).items()))

# ---------- УСЕ РАЗОМ: прибуток, падіння і скільки угод на день (06.12.2026, власниця: «з урахуванням усього, і як вплине на кількість угод у день») ----------
pr("\n=== УСЕ РАЗОМ: ЗНАХІДКИ ДНЯ ПО КРОКАХ ($10 на угоду) ===")
def fmt3(d_, days):
    o = d_.sort_values("t_out"); e = o.u.cumsum().to_numpy(); dd = (e - np.maximum.accumulate(e)).min(); mo = o.u.groupby(pd.to_datetime(o.t_out, unit="s").dt.to_period("M")).sum()
    perday = o.groupby(pd.to_datetime(o.t_in, unit="s").dt.date).size()
    late = o[o.t_in >= pd.Timestamp("2025-01-01").timestamp()].u.sum()
    return (f"УСЬОГО ${o.u.sum():+,.0f} · падіння ${dd:,.0f} · найгірший місяць ${mo.min():+,.0f} · місяців у плюсі {100*(mo > 0).mean():.0f}% · угод {len(o)} · "
            f"на день у середньому {len(o)/days:.1f} · у день з сигналами {perday.mean():.1f} · найбільше за день {perday.max()} · лише 2025–26 ${late:+,.0f}").replace(",", " ")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    days = (D.t_in.max() - D.t_in.min()) / 86400
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].reset_index(drop=True)
    sb = SB[(SB.t_in >= D.t_in.min()) & (SB.t_in <= D.t_in.max())]; bb = BB[(BB.t_in >= D.t_in.min()) & (BB.t_in <= D.t_in.max())]
    isfl = np.array([regime3(t) == "боковик" for t in base.t_in]); k1 = base[~(isfl & (base.src == "СВІНГ") & ~base.flip.astype(bool) & (base.sig.astype(str) == "boll"))]
    k2 = pd.concat([k1, sb[sb.kind.str.startswith("BOXF")]], ignore_index=True)
    k3 = pd.concat([k2, bb], ignore_index=True).reset_index(drop=True)
    st3, p1 = tagsig(k3); sd_ = k3.side.to_numpy(); nontd = (k3.src != "ІНТРАДЕЙ").to_numpy()
    k4 = k3[~((st3 == "тиск угору") & (sd_ < 0))]; k5 = k3[~(((st3 == "тиск угору") & (sd_ < 0)) | ((p1 == "біля дна") & nontd))]
    pr(f"  {lab} ({days:.0f} днів):")
    for nm, d_ in (("0. як зараз (S3b)", base), ("1. + без болінджера в боковику", k1), ("2. + BOXF", k2), ("3. + великий прямокутник", k3),
                   ("4. + без SHORT при «сходинках угору»", k4), ("5. + без СВІНГ/ВІДСКОК біля дна коридору BTC", k5)):
        pr(f"    {nm}: {fmt3(d_, days)}")

# ---------- ПАЧКА: ЛИШЕ 10 НАЙКРАЩИХ + РОЗБІР ЛИПНЯ 2026 (07.12.2026, власниця) ----------
# Записано ДО запуску. Набір = кроки 1–4 (увімкнено власницею 07.12). Якщо на одному 4-год барі більше 10 СВІНГів в один бік — беремо лише 10:
#  Т0 усі (як зараз) · Т1 випадкові 10 (контроль, середнє з 20 спроб) · Т2 10 з найбільшим сплеском обсягу (volx) · Т3 10 з найвужчим стопом (risk_pct)
#  · Т4 10 з найширшим стопом · Т5 спершу donchian, потім перевернуті, rsi2, boll; всередині — більший volx.
def best4(D):
    base = dict((nm[:3], d_) for nm, d_, _ in sets(D.reset_index(drop=True)))["S3b"].reset_index(drop=True)
    sb = SB[(SB.t_in >= D.t_in.min()) & (SB.t_in <= D.t_in.max())]; bb = BB[(BB.t_in >= D.t_in.min()) & (BB.t_in <= D.t_in.max())]
    isfl = np.array([regime3(t) == "боковик" for t in base.t_in]); k1 = base[~(isfl & (base.src == "СВІНГ") & ~base.flip.astype(bool) & (base.sig.astype(str) == "boll"))]
    k3 = pd.concat([k1, sb[sb.kind.str.startswith("BOXF")], bb], ignore_index=True).reset_index(drop=True)
    st3, p1 = tagsig(k3); return k3[~((st3 == "тиск угору") & (k3.side.to_numpy() < 0))].reset_index(drop=True)
def cap10(df, key, seed=None):
    sw = df[df.src == "СВІНГ"].copy(); oth = df[df.src != "СВІНГ"]; sw["bar"] = (sw.t_in // 14400).astype(int)
    if seed is not None: sw["k"] = np.random.default_rng(seed).random(len(sw))
    else: sw["k"] = key(sw)
    sw = sw.sort_values("k", ascending=False).groupby(["bar", "side"]).head(10)
    return pd.concat([oth, sw.drop(columns=["bar", "k"])], ignore_index=True)
prio = {"donchian": 3, "rsi2": 1, "boll": 0}
pr("\n=== ПАЧКА: ЛИШЕ 10 НАЙКРАЩИХ СВІНГів НА БАРІ (поверх кроків 1–4) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    days = (D.t_in.max() - D.t_in.min()) / 86400; k4 = best4(D)
    big = k4[k4.src == "СВІНГ"].groupby([(k4[k4.src == "СВІНГ"].t_in // 14400).astype(int), "side"]).size()
    pr(f"  {lab}: барів, де більше 10 СВІНГів в один бік: {(big > 10).sum()} (угод у них {big[big > 10].sum()}, понад 10 — {(big[big > 10] - 10).sum()})")
    pr(f"    Т0 усі: {fmt3(k4, days)}")
    rs = [cap10(k4, None, seed=s_) for s_ in range(20)]
    tot = np.mean([r.u.sum() for r in rs]); dds = np.mean([((r.sort_values('t_out').u.cumsum()) - r.sort_values('t_out').u.cumsum().cummax()).min() for r in rs])
    pr(f"    Т1 випадкові 10 (середнє з 20): УСЬОГО ${tot:+,.0f} · падіння ${dds:,.0f}".replace(",", " "))
    for nm, key in (("Т2 найбільший сплеск обсягу", lambda d: d.volx.fillna(0)), ("Т3 найвужчий стоп", lambda d: -d.risk_pct.fillna(1)),
                    ("Т4 найширший стоп", lambda d: d.risk_pct.fillna(0)), ("Т5 donchian → перевернуті → rsi2 → boll, далі обсяг", lambda d: np.array([prio.get(str(s_), 0) + (2 if f else 0) for s_, f in zip(d.sig, d.flip)]) + d.volx.fillna(0).to_numpy() / 100)):
        pr(f"    {nm}: {fmt3(cap10(k4, key), days)}")

pr("\n=== РОЗБІР ЛИПНЯ 2026: КОЖНА SHORT-УГОДА (набір кроків 1–4, $10) ===")
k4 = best4(ALL[ALL.t_in >= pd.Timestamp("2024-01-01").timestamp()])
k4["m"] = pd.to_datetime(k4.t_out, unit="s").dt.to_period("M")
g = k4[(k4.m == pd.Period("2026-07")) & (k4.side < 0)].sort_values("t_in")
def bch(t, n):
    d = int(t // 86400) - 1
    return 100 * (BD.loc[d] / BD.loc[d - n] - 1) if (d in BD.index and d - n in BD.index) else float("nan")
pr(f"  SHORT, що закрились у липні 2026: {len(g)} угод · ${g.u.sum():+.0f} · у плюсі {100*(g.u > 0).mean():.0f}%")
for r in g.itertuples():
    s_ = signs(int(r.t_in // 86400) - 1) or {}
    pr(f"   {pd.Timestamp(r.t_in, unit='s'):%m-%d %H} {r.src}{' 🔄' if r.flip else ''} {getattr(r, 'sig', '') if isinstance(getattr(r, 'sig', ''), str) else ''} {getattr(r, 'sym', '') if isinstance(getattr(r, 'sym', ''), str) else ''} · ринок {regime3(r.t_in)} · BTC за 3д {bch(r.t_in, 3):+.1f}% 7д {bch(r.t_in, 7):+.1f}% 20д {bch(r.t_in, 20):+.1f}% · {s_.get('П1 коридор', '')} · {s_.get('П3 сходинки', '')} · {s_.get('П4 серія', '')} → ${r.u:+.1f} (закрито {pd.Timestamp(r.t_out, unit='s'):%m-%d})")
bd_ = BDD[(BDD.index >= int(pd.Timestamp('2026-06-01').timestamp() // 86400)) & (BDD.index <= int(pd.Timestamp('2026-08-05').timestamp() // 86400))]
pr("  BTC по днях (закриття): " + " · ".join(f"{pd.Timestamp(int(d) * 86400, unit='s'):%m-%d} {c:,.0f}".replace(",", " ") + ("Б" if flat30(int(d)) else "") for d, c in bd_.c.items()))
pr("  (Б = офіс вважав боковиком)")

# ---------- НАМИСТИНКА: SHORT ПІСЛЯ ОБВАЛУ, КОЛИ BTC УЖЕ ВІДСКАКУЄ (07.12.2026, розбір липня 2026) ----------
# Записано ДО запуску. Розбір v15: у червні BTC упав 71→61 тис., у липні відскочив; SHORT-и (rsi2, donchian, ІНТРАДЕЙ) масово ловили стопи.
#  R5 «після обвалу»: за 30 днів до вчора BTC мав падіння від максимуму до мінімуму ≥15%, а вчорашнє закриття вже ≥5% вище того мінімуму → SHORT не беремо.
#  R6 «монета ламається вниз, а BTC росте»: СВІНГ donchian SHORT, коли BTC за 20 днів ≥ +5% → не беремо.
#  R7 «пізній SHORT»: будь-який SHORT, коли BTC за 20 днів уже ≤ −15% → не беремо.
def btc_feat(t):
    d = int(t // 86400) - 1
    if d - 30 not in BDD.index or d not in BDD.index: return None
    w = BDD.loc[d - 30:d]; im = int(np.argmin(w.l.to_numpy())); mx = w.h.to_numpy()[:im + 1].max(); mn = w.l.to_numpy()[im]
    c20 = BDD.c.loc[d] / BDD.c.loc[d - 20] - 1 if d - 20 in BDD.index else 0.0
    return {"crash": (mn / mx - 1) <= -0.15, "bounce": BDD.c.loc[d] / mn - 1 >= 0.05, "c20": c20}
pr("\n=== НАМИСТИНКА: SHORT ПІСЛЯ ОБВАЛУ / ПРОТИ РОСТУ BTC (поверх кроків 1–4) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі чотири)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    days = (D.t_in.max() - D.t_in.min()) / 86400; k4 = best4(D)
    F = [btc_feat(t) or {"crash": False, "bounce": False, "c20": 0.0} for t in k4.t_in]
    sh = (k4.side < 0).to_numpy(); r5 = sh & np.array([f["crash"] and f["bounce"] for f in F])
    r6 = sh & (k4.src == "СВІНГ").to_numpy() & (k4.sig.astype(str) == "donchian").to_numpy() & ~k4.flip.astype(bool).to_numpy() & np.array([f["c20"] >= 0.05 for f in F])
    r7 = sh & np.array([f["c20"] <= -0.15 for f in F])
    pr(f"  {lab}:")
    for nm, m in (("кроки 1–4", np.zeros(len(k4), bool)), ("R5 без SHORT після обвалу на відскоку", r5), ("R6 без donchian SHORT, коли BTC росте", r6), ("R7 без пізніх SHORT", r7), ("R5 + R6", r5 | r6), ("R5 + R6 + R7", r5 | r6 | r7)):
        g = k4[m]; d_ = k4[~m]; mo = d_.groupby(pd.to_datetime(d_.t_out, unit="s").dt.to_period("M")).u.sum().sort_values()
        e_ = g[g.t_in < pd.Timestamp("2025-01-01").timestamp()].u; l_ = g[g.t_in >= pd.Timestamp("2025-01-01").timestamp()].u
        pr(f"    {nm} (прибрано {int(m.sum())}, вони ${g.u.sum():+.0f}; 2022–24 ${e_.mean() if len(e_) else 0:+.2f}/угоду, 2025–26 ${l_.mean() if len(l_) else 0:+.2f}/угоду): {fmt3(d_, days)} · 3 найгірші місяці: " + " · ".join(f"{p} ${v:+.0f}" for p, v in mo.head(3).items()))


# ---------- СКІЛЬКИ ТРИМАТИ ПАСТКУ/ПРЯМОКУТНИК І ФАНДИНГ (07.12.2026, власниця: «120 і 20 діб на ф'ючерсі — ти впевнений?») ----------
# Записано ДО запуску. Ті самі сигнали, різний найдовший строк (закриваємо за ринком, якщо не стоп і не тейк).
# Фандинг ф'ючерсів — ГІПОТЕЗА: 0,03% позиції на добу (≈0,01% кожні 8 год), завжди як витрата; позиція = $10 / відстань до стопу.
FUND = 0.0003
pr("\n=== СКІЛЬКИ ТРИМАТИ: ПАСТКА (BOXF) І ПРЯМОКУТНИК, З ФАНДИНГОМ ===")
def hold_rep(df, nm):
    if not len(df): return
    dd_ = (df.t_out - df.t_in) / 86400; f_ = 10 * FUND * dd_ / df.rp; net = df.u - f_
    pr(f"    {nm}: {len(df)} угод · ${df.u.mean():+.2f}/угоду без фандингу · фандинг ${f_.mean():.2f} · ЧИСТИМИ ${net.mean():+.2f}/угоду, разом ${net.sum():+,.0f} · у плюсі {100*(net > 0).mean():.0f}% · ".replace(",", " ")
       + f"тримали в середньому {dd_.mean():.1f} дн (половина угод ≤ {dd_.median():.1f} дн, 90% ≤ {dd_.quantile(.9):.0f} дн) · 2022–24 ${net[df.t_in < pd.Timestamp('2025-01-01').timestamp()].mean():+.2f} / 2025–26 ${net[df.t_in >= pd.Timestamp('2025-01-01').timestamp()].mean():+.2f}")
for hd in (3, 5, 10, 20):
    HB_SB = hd * 6; sb_ = side_beads(); hold_rep(sb_[sb_.kind.str.startswith("BOXF")], f"ПАСТКА до {hd} дн")
for hd in (10, 20, 30, 60, 120):
    HB_BB = hd * 6; bb_ = big_box()
    hold_rep(bb_[bb_.kind == "E1"], f"ПРЯМОКУТНИК пробій до {hd} дн"); hold_rep(bb_[bb_.kind == "E2"], f"ПРЯМОКУТНИК другий вхід до {hd} дн")

# ---------- ЧОМУ ОФІС «СЛІПИЙ» ПІСЛЯ ОБВАЛУ: ІНДИКАТОРИ BTC І НАШІ SHORT/LONG (07.12.2026, власниця: «майже 2 місяці помилок підряд — знайди закономірність; RSI, ковзні, усі лінії») ----------
# Записано ДО запуску. ЗОВНІШНЄ (класичні індикатори), ГІПОТЕЗИ. BTC, денні, на вчорашньому закритті:
#  RSI14 · ціна над/під MA20, MA50, MA200 · MA20 росте/падає (за 5 днів) · MACD 12/26/9: гістограма >0/<0 і росте/падає · ADX14 і хто сильніший (+DI/−DI)
#  · від 30-денного мінімуму (%) · скільки днів минуло від 30-денного мінімуму («завмер») · обвал (≥15% за 30 днів) · наша власна серія: результат останніх 30 закритих угод у цей бік.
# Чесність: правило ВИБИРАЄМО лише на 2022–24 (кошик, де SHORT ≤ −$1 на угоду і ≥ 50 угод), ПЕРЕВІРЯЄМО на 2025–26, яких при виборі не бачили.
_c = BDD.c; _h = BDD.h; _l = BDD.l
_rsi = (lambda d: 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()))(_c.diff())
_m20, _m50, _m200 = _c.rolling(20).mean(), _c.rolling(50).mean(), _c.rolling(200).mean()
_macd = _c.ewm(span=12, adjust=False).mean() - _c.ewm(span=26, adjust=False).mean(); _hist = _macd - _macd.ewm(span=9, adjust=False).mean()
_tr = pd.concat([_h - _l, (_h - _c.shift()).abs(), (_l - _c.shift()).abs()], axis=1).max(axis=1); _atr = _tr.ewm(alpha=1/14, adjust=False).mean()
_up = _h.diff(); _dn = -_l.diff(); _pdm = _up.where((_up > _dn) & (_up > 0), 0.0); _mdm = _dn.where((_dn > _up) & (_dn > 0), 0.0)
_pdi = 100 * _pdm.ewm(alpha=1/14, adjust=False).mean() / _atr; _mdi = 100 * _mdm.ewm(alpha=1/14, adjust=False).mean() / _atr
_adx = (100 * (_pdi - _mdi).abs() / (_pdi + _mdi)).ewm(alpha=1/14, adjust=False).mean()
_lo30 = _l.rolling(30).min(); _hi30 = _h.rolling(30).max()
_dsl = _l.rolling(30).apply(lambda x: 29 - int(np.argmin(x)), raw=True)
def ind(t):
    d = int(t // 86400) - 1
    if d not in BDD.index or pd.isna(_m200.get(d, np.nan)): return None
    q = lambda b, edges, names: names[int(np.searchsorted(edges, b, side="right"))]
    return {"RSI14": q(_rsi[d], [30, 45, 55, 70], ["<30", "30–45", "45–55", "55–70", ">70"]),
            "ціна vs MA20": "над" if _c[d] > _m20[d] else "під", "ціна vs MA50": "над" if _c[d] > _m50[d] else "під", "ціна vs MA200": "над" if _c[d] > _m200[d] else "під",
            "MA20 за 5 днів": "росте" if _m20[d] > _m20.get(d - 5, np.nan) else "падає",
            "MACD": ("гіст>0" if _hist[d] > 0 else "гіст<0") + (" і росте" if _hist[d] > _hist.get(d - 1, np.nan) else " і падає"),
            "ADX": ("слабкий <20" if _adx[d] < 20 else ("сильний >30" if _adx[d] > 30 else "20–30")) + (" вгору" if _pdi[d] > _mdi[d] else " вниз"),
            "від 30д мінімуму": q(100 * (_c[d] / _lo30[d] - 1), [3, 8, 15], ["0–3%", "3–8%", "8–15%", ">15%"]),
            "днів від 30д мінімуму": q(_dsl[d], [3, 10, 20], ["0–3", "4–10", "11–20", ">20"]),
            "обвал 30д ≥15%": "так" if (_lo30[d] / _hi30[d] - 1) <= -0.15 else "ні",
            "обвал і дно 7+ днів": "так" if ((_lo30[d] / _hi30[d] - 1) <= -0.15 and _dsl[d] >= 7) else "ні",
            "MA20 росте, ціна під MA50": "так" if (_m20[d] > _m20.get(d - 5, np.nan) and _c[d] < _m50[d]) else "ні"}
pr("\n=== ІНДИКАТОРИ BTC І НАШІ УГОДИ (кроки 1–4, 2022–26 без ІНТРАДЕЮ і 2024–26 з ним) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    days = (D.t_in.max() - D.t_in.min()) / 86400; k4 = best4(D).sort_values("t_in").reset_index(drop=True)
    I = [ind(t) for t in k4.t_in]; ok = np.array([i is not None for i in I]); k4 = k4[ok].reset_index(drop=True); I = [i for i in I if i is not None]
    for f in I[0]: k4[f] = [i[f] for i in I]
    # власна серія: сума останніх 30 закритих угод у цей бік (лише закриті ДО входу)
    ser = []
    for sd in (1, -1):
        g = k4[k4.side == sd]; o = g.sort_values("t_out"); to = o.t_out.to_numpy(); cu = np.concatenate([[0], np.cumsum(o.u.to_numpy())])
        for i, r in g.iterrows():
            j = int(np.searchsorted(to, r.t_in)); ser.append((i, cu[j] - cu[max(0, j - 30)] if j >= 10 else 0.0))
    s_ = dict(ser); k4["наші 30 останніх у цей бік"] = [("≤ −$150" if s_[i] <= -150 else ("−150…0" if s_[i] < 0 else "≥ 0")) for i in k4.index]
    k4["late"] = k4.t_in >= pd.Timestamp("2025-01-01").timestamp(); k4["early"] = ~k4.late
    pr(f"  {lab}:")
    feats = [c for c in I[0]] + ["наші 30 останніх у цей бік"]
    for sd in (-1, 1):
        g0 = k4[k4.side == sd]; pr(f"   {'SHORT' if sd < 0 else 'LONG'} ({len(g0)} угод, ${g0.u.mean():+.2f}) — $ на угоду [2022–24 / 2025–26]:")
        for f in feats:
            pr(f"     {f}: " + " · ".join(f"{k} {len(g)} ${g.u.mean():+.2f} [{g[g.early].u.mean():+.2f}/{g[g.late].u.mean():+.2f}]" for k, g in g0.groupby(f)))
    if lo is None:
        # чесний вибір: SHORT-кошики, де 2022–24 ≤ −$1/угоду і ≥ 50 угод (лише ранні дані) → перевірка на 2025–26
        sh = k4[k4.side < 0]; pick = []
        for f in feats:
            for k, g in sh[sh.early].groupby(sh[sh.early][f]):
                if len(g) >= 50 and g.u.mean() <= -1.0: pick.append((f, k))
        pr(f"   ВИБРАНО на 2022–24 (SHORT ≤ −$1, ≥50 угод): " + (" · ".join(f"{f} = {k}" for f, k in pick) or "нічого"))
        for f, k in pick:
            m = (k4.side < 0) & (k4[f] == k); g = k4[m]
            pr(f"     {f} = {k}: 2025–26 ці SHORT ${g[g.late].u.mean():+.2f}/угоду ({int(g.late.sum())}) · без них: {fmt3(k4[~m], days)}")
        if pick:
            m = np.zeros(len(k4), bool)
            for f, k in pick: m |= ((k4.side < 0) & (k4[f] == k)).to_numpy()
            pr(f"     УСІ ВИБРАНІ РАЗОМ: прибрано {int(m.sum())} · {fmt3(k4[~m], days)}")
        pr(f"     для порівняння кроки 1–4: {fmt3(k4, days)}")

# ---------- ТРИ НОВІ ФІЛЬТРИ РАЗОМ (07.12.2026) ----------
# Записано ДО запуску; кожен був мінусом в ОБОХ періодах (v16, v18):
#  R7 SHORT, коли BTC за 20 днів уже ≤ −15% («пізній SHORT»);  R8 SHORT, коли RSI14 BTC > 70 («біткоїн перегрітий угору»);
#  R9 LONG, коли MA20 BTC росте, а ціна під MA50 («відскок у ведмежому ринку»).
pr("\n=== ТРИ НОВІ ФІЛЬТРИ (R7 пізній SHORT, R8 SHORT при RSI>70, R9 LONG на відскоку під MA50) поверх кроків 1–4 ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    days = (D.t_in.max() - D.t_in.min()) / 86400; k4 = best4(D).reset_index(drop=True)
    I = [ind(t) for t in k4.t_in]; F = [btc_feat(t) or {"c20": 0.0} for t in k4.t_in]
    sh = (k4.side < 0).to_numpy(); lg = ~sh
    r7 = sh & np.array([f["c20"] <= -0.15 for f in F]); r8 = sh & np.array([bool(i) and i["RSI14"] == ">70" for i in I])
    r9 = lg & np.array([bool(i) and i["MA20 росте, ціна під MA50"] == "так" for i in I])
    pr(f"  {lab}:")
    for nm, m in (("кроки 1–4", np.zeros(len(k4), bool)), ("+ R7", r7), ("+ R8", r8), ("+ R9", r9), ("+ R7 + R8 + R9", r7 | r8 | r9)):
        g = k4[m]; d_ = k4[~m]; mo = d_.groupby(pd.to_datetime(d_.t_out, unit="s").dt.to_period("M")).u.sum().sort_values()
        pr(f"    {nm} (прибрано {int(m.sum())}, вони ${g.u.sum():+.0f}): {fmt3(d_, days)} · 3 найгірші місяці: " + " · ".join(f"{p} ${v:+.0f}" for p, v in mo.head(3).items()))


# ---------- ВИХІД МОНЕТИ З КАНАЛУ/КОРОБКИ ЯК ПІДКАЗКА ДЛЯ ІНШИХ СИГНАЛІВ (07.12.2026, ідея власниці) ----------
# Записано ДО запуску. Для кожної монети на денних: подія «вихід з каналу» = закриття за межею коробки з 30 днів (ширина 8–60%, вчора всередині),
# вгору або вниз. Для кожної нашої угоди: чи був такий вихід цієї монети за останні 10 днів до входу, і в який бік відносно угоди
# (за виходом / проти виходу / не було). Окремо великі коробки 60–250 днів (як ПРЯМОКУТНИК). ГІПОТЕЗА. Дивимось $ на угоду [2022–24 / 2025–26].
def exits(L, wmin, wmax):
    ev = {}
    for s_, (t4, H4, L4, C4) in B4.items():
        d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": H4, "l": L4, "c": C4}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        ix = d.index.to_numpy(); h = d.h.to_numpy(); l = d.l.to_numpy(); c = d.c.to_numpy(); out = []
        for k in range(L + 1, len(c)):
            top = h[k - L:k].max(); bot = l[k - L:k].min()
            if not (bot > 0 and wmin <= top / bot - 1 <= wmax and bot < c[k - 1] < top): continue
            if c[k] > top: out.append((int(ix[k]), 1))
            elif c[k] < bot: out.append((int(ix[k]), -1))
        ev[s_] = (np.array([o[0] for o in out]), np.array([o[1] for o in out]))
    return ev
EV30 = exits(30, 0.08, 0.60); EVBIG = exits(120, 0.10, 0.60)
def tag_exit(df, ev, win=10):
    out = []
    for r in df.itertuples():
        sy = getattr(r, "sym", None)
        if not isinstance(sy, str) or sy not in ev: out.append("—"); continue
        dd, ss = ev[sy]; d0 = int(r.t_in // 86400) - 1; j = int(np.searchsorted(dd, d0, side="right")) - 1
        if j < 0 or d0 - dd[j] > win: out.append("не було"); continue
        out.append("за виходом" if ss[j] == r.side else "проти виходу")
    return out
pr("\n=== ВИХІД МОНЕТИ З КАНАЛУ ЯК ПІДКАЗКА (кроки 1–4) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    days = (D.t_in.max() - D.t_in.min()) / 86400; k4 = best4(D).reset_index(drop=True)
    k4["e30"] = tag_exit(k4, EV30); k4["ebig"] = tag_exit(k4, EVBIG, 20); k4["late"] = k4.t_in >= pd.Timestamp("2025-01-01").timestamp()
    pr(f"  {lab}:")
    for col, nm in (("e30", "канал 30 днів, вихід за 10 днів"), ("ebig", "коробка 120 днів, вихід за 20 днів")):
        for (src, sd), g0 in k4.groupby(["src", "side"]):
            if len(g0) < 60: continue
            pr(f"   {nm} · {src} {'LONG' if sd > 0 else 'SHORT'}: " + " · ".join(f"{k} {len(g)} ${g.u.mean():+.2f} [{g[~g.late].u.mean():+.2f}/{g[g.late].u.mean():+.2f}]" for k, g in g0.groupby(col)))
    m = (k4.e30 == "проти виходу").to_numpy()
    pr(f"   якщо прибрати всі угоди ПРОТИ виходу з 30-денного каналу (прибрано {int(m.sum())}, вони ${k4[m].u.sum():+.0f}): {fmt3(k4[~m], days)}")
    pr(f"   кроки 1–4: {fmt3(k4, days)}")

# ---------- ТОП-МОНЕТИ ДНЯ (найбільше виросли / впали за 24 год, як вкладка Binance) (07.12.2026, ідея власниці) ----------
# Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА. Всесвіт — монети СВІНГу (≈60 великих; дрібних пампів тут немає — обмеження).
# 1) Наші угоди: чи була монета в ТОП-5 зростання / ТОП-5 падіння за 24 год (4-год свічки, до входу) — $ на угоду [2022–24 / 2025–26].
# 2) Окремі входи щодня о 00:00 UTC у ТОП-3 зростання і ТОП-3 падіння (крок 24 год ≥ 8%): продовження (за рухом) або розворот (проти руху);
#    стоп 1,5 × ATR14 денного, ціль 2 стопи, до 3 діб; окремо в бик / ведмідь / боковик BTC.
C4 = {s: pd.Series(v[3], index=v[0].astype(int)) for s, v in B4.items()}
CH24 = pd.DataFrame({s: (c / c.shift(6) - 1) for s, c in C4.items() if s != "BTCUSDT"})
def mover_tag(df, n=5):
    out = []
    for r in df.itertuples():
        sy = getattr(r, "sym", None); b = int(r.t_in // 14400 * 14400) - 14400
        if not isinstance(sy, str) or sy not in CH24.columns or b not in CH24.index: out.append("—"); continue
        row = CH24.loc[b].dropna()
        if sy not in row.index or len(row) < 20: out.append("—"); continue
        rk = row.rank(ascending=False); k = rk[sy]
        out.append("ТОП зростання" if k <= n else ("ТОП падіння" if k > len(row) - n else "решта"))
    return out
pr("\n=== ТОП-МОНЕТИ ДНЯ (найбільше виросли / впали за 24 год) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    k4 = best4(D).reset_index(drop=True); k4["mv"] = mover_tag(k4); k4["late"] = k4.t_in >= pd.Timestamp("2025-01-01").timestamp()
    pr(f"  {lab}: наші угоди, коли монета була в ТОП-5 за 24 год:")
    for (src, sd), g0 in k4.groupby(["src", "side"]):
        if len(g0) < 60: continue
        pr(f"   {src} {'LONG' if sd > 0 else 'SHORT'}: " + " · ".join(f"{k} {len(g)} ${g.u.mean():+.2f} [{g[~g.late].u.mean():+.2f}/{g[g.late].u.mean():+.2f}]" for k, g in g0.groupby("mv")))
# 2) окремі входи в топ-монети
mv_rows = []
for s, (t4, H4, L4, Cc) in B4.items():
    if s == "BTCUSDT": continue
    d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": H4, "l": L4, "c": Cc}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    tr_ = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()], axis=1).max(axis=1); d["atr"] = tr_.rolling(14).mean(); d["ch"] = d.c / d.c.shift(1) - 1
    d["sym"] = s; mv_rows.append(d.reset_index())
MV = pd.concat(mv_rows, ignore_index=True).dropna()
MV["rk_up"] = MV.groupby("d").ch.rank(ascending=False); MV["rk_dn"] = MV.groupby("d").ch.rank(ascending=True)
trades = []
for r in MV[((MV.rk_up <= 3) & (MV.ch >= 0.08)) | ((MV.rk_dn <= 3) & (MV.ch <= -0.08))].itertuples():
    t4, H4, L4, Cc = B4[r.sym]; j0 = int(np.searchsorted(t4, (r.d + 1) * 86400))
    if j0 >= len(Cc) - 2: continue
    mvd = 1 if r.ch > 0 else -1
    for mode, sd in (("продовження", mvd), ("розворот", -mvd)):
        e = r.c; risk = 1.5 * r.atr; slv = e - sd * risk; tpv = e + sd * 2 * risk; rp = risk / e
        if rp < 0.003: continue
        Rv, how, jx = walk2(H4, L4, Cc, j0, 18, sd, e, slv, tpv)
        trades.append(dict(src="ТОП-МОНЕТИ", kind=f"{'зростання' if mvd > 0 else 'падіння'} → {mode}", side=sd, t_in=(r.d + 1) * 86400, t_out=t4[jx] + 14400, u=10 * (Rv - cost(how, rp)), reg=regime3((r.d + 1) * 86400), ch=r.ch))
TM = pd.DataFrame(trades)
if len(TM):
    TM["late"] = TM.t_in >= pd.Timestamp("2025-01-01").timestamp()
    pr("  окремі входи (ТОП-3 за добу, рух ≥ 8%; стоп 1,5 ATR, ціль 2 стопи, до 3 діб):")
    for k, g in TM.groupby("kind"):
        pr(f"   {k}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100*(g.u > 0).mean():.0f}% · [2022–24 ${g[~g.late].u.mean():+.2f} / 2025–26 ${g[g.late].u.mean():+.2f}] · "
           + " · ".join(f"{rg} {len(x)} ${x.u.mean():+.2f}" for rg, x in g.groupby("reg")))
        for lo_, hi_ in ((0.08, 0.15), (0.15, 0.30), (0.30, 9)):
            x = g[(g.ch.abs() >= lo_) & (g.ch.abs() < hi_)]
            if len(x) >= 20: pr(f"      рух {int(lo_*100)}–{int(hi_*100) if hi_ < 9 else '∞'}%: {len(x)} угод ${x.u.mean():+.2f} [{x[~x.late].u.mean():+.2f}/{x[x.late].u.mean():+.2f}]")


# ---------- ФАНДИНГ: ПОВТОР (до 60 діб) І СВІНГ (до 10 діб) (07.12.2026, обіцяна перевірка) ----------
# Записано ДО запуску. Фандинг ГІПОТЕЗА 0,03% позиції на добу; позиція = $10 / відстань до стопу. ПОВТОР — також строк 10/20/30 діб.
pr("\n=== ФАНДИНГ: ПОВТОР І СВІНГ ===")
R_ = RPd[RPd.dow != 4].copy(); R_["late"] = R_.t_in >= pd.Timestamp("2025-01-01").timestamp()
for hd, uc, dc in ((10, "u10", "d10"), (20, "u20", "d20"), (30, "u30", "d30"), (60, "u", None)):
    dd_ = R_[dc] if dc else (R_.t_out - R_.t_in) / 86400; f_ = 10 * FUND * dd_ / R_.rp; net = R_[uc] - f_
    pr(f"  ПОВТОР до {hd} діб: {len(R_)} угод · без фандингу ${R_[uc].mean():+.2f} · фандинг ${f_.mean():.2f} · ЧИСТИМИ ${net.mean():+.2f}/угоду · у плюсі {100*(net > 0).mean():.0f}% · тримали в середньому {dd_.mean():.1f} дн (90% ≤ {dd_.quantile(.9):.0f}) · 2022–24 ${net[~R_.late].mean():+.2f} / 2025–26 ${net[R_.late].mean():+.2f}")
S_ = A.dropna(subset=["risk_pct"]); dd_ = (S_.t_out - S_.t_in) / 86400; f_ = 10 * FUND * dd_ / S_.risk_pct.clip(lower=1e-4)
pr(f"  СВІНГ (до 10 діб): {len(S_)} угод · без фандингу ${S_.u.mean():+.2f} · фандинг ${f_.mean():.2f} · тримали в середньому {dd_.mean():.1f} дн")

# ---------- ПОШУК КОШИКІВ З ВІНРЕЙТОМ 70%+ (08.12.2026, власниця: «збільшити вінрейт до 70% мінімум») ----------
# Записано ДО запуску. Усі угоди кроків 1–4 + R7–R9 (2024–26, усі види). Ознаки при вході: вид сигналу і напрям, день тижня, режим BTC, RSI14 BTC, ціна vs MA20/50/200,
# MACD, ADX, від 30д мінімуму, днів від мінімуму, ТОП-5 за 24 год. Перебираємо всі пари ознак (кошик = вид/напрям + 1–2 ознаки).
# ВИБІР лише на 2024 (n ≥ 25, у плюсі ≥ 70%, $ > 0) → ПЕРЕВІРКА на 2025–26 (не бачили). Показуємо, скільки вибраних утримали ≥ 65% і плюс.
pr("\n=== ПОШУК КОШИКІВ З ВІНРЕЙТОМ 70%+ (вибір на 2024, перевірка 2025–26) ===")
import itertools
D = ALL[ALL.t_in >= pd.Timestamp("2024-01-01").timestamp()]
k4 = best4(D).reset_index(drop=True)
I = [ind(t) for t in k4.t_in]; ok_ = np.array([i is not None for i in I]); k4 = k4[ok_].reset_index(drop=True); I = [i for i in I if i is not None]
F = [btc_feat(t) or {"c20": 0.0} for t in k4.t_in]
k4 = k4[~(((k4.side < 0).to_numpy() & np.array([f["c20"] <= -0.15 for f in F])) | ((k4.side < 0).to_numpy() & np.array([i["RSI14"] == ">70" for i in I])) | ((k4.side > 0).to_numpy() & np.array([i["MA20 росте, ціна під MA50"] == "так" for i in I])))].reset_index(drop=True)
I = [ind(t) for t in k4.t_in]
feats = [c for c in I[0] if c not in ("обвал і дно 7+ днів",)]
for f in feats: k4[f] = [i[f] for i in I]
k4["день"] = k4.dow.map({0: "пн", 1: "вт", 2: "ср", 3: "чт", 4: "пт", 5: "сб", 6: "нд"}); k4["режим"] = [regime3(t) for t in k4.t_in]; k4["ТОП-5"] = mover_tag(k4)
k4["вид"] = [f"{r.src}{' 🔄' if r.flip else ''} {'LONG' if r.side > 0 else 'SHORT'}" for r in k4.itertuples()]
k4["yr"] = pd.to_datetime(k4.t_in, unit="s").dt.year; E_ = k4[k4.yr == 2024]; L_ = k4[k4.yr >= 2025]
pr(f"  усього угод {len(k4)} · у плюсі {100*(k4.u > 0).mean():.0f}% · ${k4.u.mean():+.2f}; 2024: {len(E_)}, 2025–26: {len(L_)}")
for v, g in k4.groupby("вид"):
    if len(g) >= 30: pr(f"   {v}: {len(g)} угод · у плюсі {100*(g.u > 0).mean():.0f}% · ${g.u.mean():+.2f}")
ff = feats + ["день", "режим", "ТОП-5"]; cand = []
for v in k4["вид"].unique():
    for a, b in itertools.combinations([None] + ff, 2):
        cols = ["вид"] + [x for x in (a, b) if x]
        for key, g in E_[E_["вид"] == v].groupby(cols[1:] if len(cols) > 1 else ["вид"]):
            if len(g) < 25 or (g.u > 0).mean() < 0.70 or g.u.mean() <= 0: continue
            key = key if isinstance(key, tuple) else (key,)
            m = L_["вид"] == v
            for c_, k_ in zip(cols[1:], key): m &= L_[c_] == k_
            h = L_[m]; cand.append((v, tuple(zip(cols[1:], key)), len(g), (g.u > 0).mean(), g.u.mean(), len(h), (h.u > 0).mean() if len(h) else np.nan, h.u.mean() if len(h) else np.nan))
C_ = pd.DataFrame(cand, columns=["вид", "умова", "n24", "wr24", "u24", "n25", "wr25", "u25"]).drop_duplicates(subset=["вид", "умова"])
pr(f"  кошиків, вибраних на 2024 (≥70% у плюсі, ≥25 угод): {len(C_)}")
good = C_[(C_.n25 >= 15) & (C_.wr25 >= 0.65) & (C_.u25 > 0)].sort_values("wr25", ascending=False)
pr(f"  з них на 2025–26 утримали ≥65% у плюсі і плюс (≥15 угод): {len(good)}")
for r in good.head(25).itertuples():
    pr(f"   {r.вид} · " + " · ".join(f"{a}={b}" for a, b in r.умова) + f": 2024 {r.n24} угод {100*r.wr24:.0f}% ${r.u24:+.2f} → 2025–26 {r.n25} угод {100*r.wr25:.0f}% ${r.u25:+.2f}")
bad = C_[(C_.n25 >= 15) & ((C_.wr25 < 0.55) | (C_.u25 <= 0))]
pr(f"  а розвалились на 2025–26 (<55% або мінус): {len(bad)} — це ціна «підгонки»")

# ---------- НАМИСТИНКИ v24 (08.12.2026, власниця: «покращуй своє рівняння, шукай ще намистинки») ----------
# Записано ДО запуску. Набір: кроки 1–4 + R7–R9 (2024–26, усі види). Вибір ЛИШЕ на 2024, перевірка на 2025–26.
#  N1 «чорний список монет»: монети, де наші угоди (усі види) у 2024 ≤ −$2 на угоду і ≥ 15 угод → прибрати; дивимось 2025–26.
#  N2 «година входу ІНТРАДЕЮ»: години UTC, де ІНТРАДЕЙ у 2024 ≤ −$3 на угоду і ≥ 20 угод → прибрати.
#  N3 «сила монети відносно BTC за 30 днів»: LONG лише на монетах сильніших за BTC, SHORT — на слабших (і навпаки) — $ на угоду.
#  N4 «СВІНГ LONG на свіжому дні BTC у бичачому ринку» (як ⭐ ВІДСКОК TOP) — $ і % у плюсі.
#  N5 «скільки наших угод уже відкрито в цей бік» на момент входу (0–5 / 6–15 / 16+).
pr("\n=== НАМИСТИНКИ v24 (вибір 2024 → перевірка 2025–26) ===")
D = ALL[ALL.t_in >= pd.Timestamp("2024-01-01").timestamp()]
k4 = best4(D).reset_index(drop=True)
I = [ind(t) for t in k4.t_in]; okm = np.array([i is not None for i in I]); k4 = k4[okm].reset_index(drop=True); I = [i for i in I if i is not None]
F = [btc_feat(t) or {"c20": 0.0} for t in k4.t_in]
k4 = k4[~(((k4.side < 0).to_numpy() & np.array([f["c20"] <= -0.15 for f in F])) | ((k4.side < 0).to_numpy() & np.array([i["RSI14"] == ">70" for i in I])) | ((k4.side > 0).to_numpy() & np.array([i["MA20 росте, ціна під MA50"] == "так" for i in I])))].reset_index(drop=True)
k4["yr"] = pd.to_datetime(k4.t_in, unit="s").dt.year; E_ = k4[k4.yr == 2024]; L_ = k4[k4.yr >= 2025]
days_ = (k4.t_in.max() - k4.t_in.min()) / 86400
pr(f"  база: {fmt3(k4, days_)}")
# N1
cs = E_[E_.sym.notna()].groupby("sym").u.agg(["mean", "size"]); black = list(cs[(cs["size"] >= 15) & (cs["mean"] <= -2)].index)
lb = L_[L_.sym.isin(black)]
pr(f"  N1 чорний список ({len(black)} монет: {', '.join(s.replace('USDT','') for s in black[:20])}): у 2025–26 ці монети {len(lb)} угод ${lb.u.mean() if len(lb) else 0:+.2f}/угоду (решта ${L_[~L_.sym.isin(black)].u.mean():+.2f}) → без них: {fmt3(k4[~(k4.sym.isin(black) & (k4.yr >= 2025))], days_)}")
# N2
td = k4[k4.src == "ІНТРАДЕЙ"].copy(); td["h"] = pd.to_datetime(td.t_in, unit="s").dt.hour
hs = td[td.yr == 2024].groupby("h").u.agg(["mean", "size"]); badh = list(hs[(hs["size"] >= 20) & (hs["mean"] <= -3)].index)
lh = td[(td.yr >= 2025) & td.h.isin(badh)]
pr(f"  N2 погані години ІНТРАДЕЮ (UTC) за 2024: {badh} → у 2025–26 ці години {len(lh)} угод ${lh.u.mean() if len(lh) else 0:+.2f} (решта ${td[(td.yr >= 2025) & ~td.h.isin(badh)].u.mean():+.2f})")
pr("     ІНТРАДЕЙ за годинами UTC [2024 / 2025–26]: " + " · ".join(f"{h}: {td[(td.h == h) & (td.yr == 2024)].u.mean():+.1f}/{td[(td.h == h) & (td.yr >= 2025)].u.mean():+.1f}" for h in range(0, 24, 1)))
# N3
def rs30(r):
    sy = getattr(r, "sym", None)
    if not isinstance(sy, str) or sy not in C4 or "BTCUSDT" not in C4: return np.nan
    b = int(r.t_in // 14400 * 14400) - 14400; c, bc = C4[sy], C4["BTCUSDT"]
    try: return (c.loc[b] / c.loc[b - 180 * 14400]) / (bc.loc[b] / bc.loc[b - 180 * 14400]) - 1
    except KeyError: return np.nan
k4["rs"] = [rs30(r) for r in k4.itertuples()]
for sd in (1, -1):
    g = k4[(k4.side == sd) & k4.rs.notna()]
    pr(f"   N3 {'LONG' if sd > 0 else 'SHORT'} — монета {'сильніша' if sd > 0 else 'слабша'} за BTC за 30 дн: " + " · ".join(f"{nm} {len(x)} ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% [{x[x.yr == 2024].u.mean():+.2f}/{x[x.yr >= 2025].u.mean():+.2f}]"
           for nm, x in (("за напрямом", g[sd * g.rs > 0]), ("проти", g[sd * g.rs <= 0]))))
# N4
sw = k4[(k4.src == "СВІНГ") & (k4.side > 0)]
isb = np.array([bool(i := ind(t)) and i["ціна vs MA200"] == "над" and i["днів від 30д мінімуму"] == "0–3" for t in sw.t_in])
x = sw[isb]; y = sw[~isb]
pr(f"  N4 СВІНГ LONG, BTC над MA200 і свіже дно BTC (0–3 дн): {len(x)} угод ${x.u.mean() if len(x) else 0:+.2f} {100*(x.u > 0).mean() if len(x) else 0:.0f}% [{x[x.yr == 2024].u.mean() if len(x) else 0:+.2f}/{x[x.yr >= 2025].u.mean() if len(x) else 0:+.2f}] · решта СВІНГ LONG ${y.u.mean():+.2f}")
# N5
o_ = k4.sort_values("t_in").reset_index(drop=True); cnt = []
for r in o_.itertuples():
    m = (o_.side == r.side) & (o_.t_in < r.t_in) & (o_.t_out > r.t_in); cnt.append(int(m.sum()))
o_["open"] = cnt
pr("  N5 скільки вже відкрито в цей бік: " + " · ".join(f"{a}–{b} {len(x)} ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% [{x[x.yr == 2024].u.mean():+.2f}/{x[x.yr >= 2025].u.mean():+.2f}]"
       for a, b in ((0, 5), (6, 15), (16, 30), (31, 999)) for x in [o_[(o_.open >= a) & (o_.open <= b)]] if len(x)))

pr("\n=== РОЗМІР РИЗИКУ НА $4 000 (набір кроки 1–4 + R7–R9, 2024–26; лінійно) ===")
base = k4
for R in (10, 15, 20, 25):
    o = base.sort_values("t_out"); u = o.u * R / 10; e = u.cumsum(); dd = (e - e.cummax()).min(); mo = u.groupby(pd.to_datetime(o.t_out, unit="s").dt.to_period("M")).sum()
    pr(f"  ризик ${R}: разом ${u.sum():+,.0f} · за рік ≈ ${u.sum() / (days_ / 365):+,.0f} · найбільше падіння ${dd:,.0f} ({100*dd/4000:.0f}% від $4 000) · найгірший місяць ${mo.min():+,.0f}".replace(",", " "))

pr("\n=== РОЗМІР РИЗИКУ: ПАДІННЯ ВІД РАХУНКУ НА ТОЙ МОМЕНТ (старт $4 000 + уже зароблене; ризик на угоду не змінюється) ===")
for R in (10, 15, 20, 25):
    o = base.sort_values("t_out"); u = (o.u * R / 10).to_numpy(); eq = 4000 + np.cumsum(u); peak = np.maximum.accumulate(np.r_[4000, eq])[1:]
    ddp = (eq - peak) / peak; i = int(np.argmin(ddp)); dd_usd = (eq - peak).min(); j = int(np.argmin(eq - peak))
    first = None
    for k in range(len(eq)):                                                    # найгірше падіння в перші 6 місяців (коли запасу ще мало)
        if o.t_out.iloc[k] - o.t_out.iloc[0] > 182 * 86400: first = k; break
    dd6 = ((eq[:first] - peak[:first]) / peak[:first]).min() if first else float("nan")
    when = pd.Timestamp(o.t_out.iloc[i], unit="s").strftime("%Y-%m"); whenj = pd.Timestamp(o.t_out.iloc[j], unit="s").strftime("%Y-%m")
    pr(f"  ризик ${R}: найбільше падіння в $ {dd_usd:,.0f} ({whenj}, рахунок перед ним ${peak[j]:,.0f}) · найбільше у % від рахунку {100*ddp[i]:.0f}% ({when}) · у перші 6 місяців {100*dd6:.0f}% · рахунок у кінці ${eq[-1]:,.0f}".replace(",", " "))

# ---------- N3 НА РАХУНКУ: LONG на монеті, що обігнала BTC за 30 днів → ризик $5 (08.12.2026) ----------
# Записано ДО запуску. Набір base (кроки 1–4 + R7–R9, 2024–26). Варіанти: V0 як є; V1 LONG «обігнала BTC» → $5; V2 такі LONG прибрати зовсім; V3 V1 + LONG «відстала» → $15.
pr("\n=== N3 НА РАХУНКУ: LONG на монеті, яка обігнала біткоїн за 30 днів ===")
b3 = base.copy(); b3["rs"] = [rs30(r) for r in b3.itertuples()]
strong = ((b3.side > 0) & (b3.rs > 0)).to_numpy(); weak = ((b3.side > 0) & (b3.rs <= 0)).to_numpy()
for nm, w in (("V0 як є ($10 усі)", np.ones(len(b3))), ("V1 LONG на монеті, що обігнала BTC → $5", np.where(strong, .5, 1.)),
              ("V2 такі LONG не брати", np.where(strong, 0., 1.)), ("V3 V1 + LONG на монеті, що відстала → $15", np.where(strong, .5, np.where(weak, 1.5, 1.)))):
    d_ = b3.assign(u=b3.u * w); d_ = d_[w > 0]
    o = d_.sort_values("t_out"); eq = 4000 + o.u.cumsum().to_numpy(); pk = np.maximum.accumulate(np.r_[4000, eq])[1:]
    pr(f"  {nm}: {fmt3(d_, days_)} · найгірше від рахунку {100*((eq - pk) / pk).min():.0f}% · у кінці ${eq[-1]:,.0f}".replace(",", " "))

# ---------- ЩО ПРАЦЮЄ ПІСЛЯ ОБВАЛУ (BTC за 20 днів ≤ −15%) (10.12.2026, власниця: «шукай намистинки, щоб не сидіти без торгівлі») ----------
# Записано ДО запуску. Беремо ВСІ наші угоди (кроки 1–4, без R7/R8/R9), 2022–26 без ІНТРАДЕЮ і 2024–26 з ним, лише дні, коли BTC за 20 днів ≤ −15%.
# Ділимо за видом/напрямом і за ознаками: днів від дна BTC, на скільки BTC уже відскочив від 30-денного дна, RSI14 BTC, MA20 BTC росте/падає.
# Вибір кошика на 2022–24 (≥ 20 угод, ≥ +$2/угоду) → перевірка 2025–26.
pr("\n=== ЩО ПРАЦЮЄ ПІСЛЯ ОБВАЛУ (BTC за 20 днів ≤ −15%) ===")
for lab, lo in (("2022-02…2026-11 (без ІНТРАДЕЮ)", None), ("2024-01…2026-11 (усі)", pd.Timestamp("2024-01-01").timestamp())):
    D = ALL if lo is None else ALL[ALL.t_in >= lo]
    if lo is None: D = D[D.src != "ІНТРАДЕЙ"]
    k4 = best4(D).reset_index(drop=True)
    F = [btc_feat(t) or {"c20": 0.0} for t in k4.t_in]; k4["c20"] = [f["c20"] for f in F]
    cr = k4[k4.c20 <= -0.15].copy()
    I = [ind(t) for t in cr.t_in]; okc = np.array([i is not None for i in I]); cr = cr[okc].reset_index(drop=True); I = [i for i in I if i is not None]
    for f in ("днів від 30д мінімуму", "від 30д мінімуму", "RSI14", "MA20 за 5 днів", "ціна vs MA20"): cr[f] = [i[f] for i in I]
    cr["вид"] = [f"{r.src}{' 🔄' if r.flip else ''} {'LONG' if r.side > 0 else 'SHORT'}" for r in cr.itertuples()]
    cr["yr"] = pd.to_datetime(cr.t_in, unit="s").dt.year; nd = len(set((cr.t_in // 86400).astype(int)))
    pr(f"  {lab}: днів після обвалу з угодами {nd}, угод {len(cr)} · ${cr.u.mean():+.2f} · у плюсі {100*(cr.u > 0).mean():.0f}%")
    for v, g in cr.groupby("вид"):
        if len(g) < 15: continue
        pr(f"   {v}: {len(g)} угод · ${g.u.mean():+.2f} · у плюсі {100*(g.u > 0).mean():.0f}% · [2022–24 {g[g.yr <= 2024].u.mean():+.2f} / 2025–26 {g[g.yr >= 2025].u.mean():+.2f}]")
        for f in ("днів від 30д мінімуму", "від 30д мінімуму", "RSI14", "MA20 за 5 днів", "ціна vs MA20"):
            pr(f"      {f}: " + " · ".join(f"{k} {len(x)} ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% [{x[x.yr <= 2024].u.mean():+.1f}/{x[x.yr >= 2025].u.mean():+.1f}]" for k, x in g.groupby(f) if len(x) >= 8))

# ---------- НЕОЧЕВИДНІ ЗАКОНОМІРНОСТІ (10.12.2026, власниця: «обійди стілець — побач 4 ніжки, хто і чому його поставив») ----------
# Записано ДО запуску. ЗОВНІШНЄ/ГІПОТЕЗА. Структура ринку, а не графік: хто, коли і чому змушений купувати/продавати. BTC годинні (Binance), 2022–26.
#  H1 «Розрив CME»: CME-ф'ючерс BTC не торгується з пт 21:00 до нд 22:00 UTC. Розрив = ціна нд 22:00 проти пт 21:00. Чи повертається ціна до рівня п'ятниці за 1 / 3 / 5 днів?
#     Угода: при розриві ≥ 1% — вхід нд 22:00 у бік закриття розриву, ціль = рівень пт, стоп = 1 розрив з іншого боку, до 5 днів.
#  H2 «Експірація опціонів» (остання п'ятниця місяця, 08:00 UTC, Deribit): рух BTC пн→пт 08:00 перед експірацією і пт 08:00→пн після; як часто розворот після.
#  H3 «Години фандингу» 00/08/16 UTC: середній рух BTC за годину ДО і ПІСЛЯ проти решти годин (натовп закриває перед оплатою?).
#  H4 «Ширина ринку»: частка монет СВІНГу над MA20 (денні). BTC на 20-денному максимумі, але над MA20 < 40% монет («вузький ріст») → BTC за 5 днів; дзеркально BTC на мінімумі, але над MA20 > 40% («приховане відновлення»).
#  H5 «ETH/BTC веде альти»: зміна ETH/BTC за 3 дні (верх/низ 20%) → середній рух інших монет СВІНГу за наступні 3 дні.
#  H6 «Початок/кінець місяця»: рух BTC у перші 3 дні місяця і останні 3 дні проти решти.
pr("\n=== НЕОЧЕВИДНІ ЗАКОНОМІРНОСТІ (BTC, 2022–26) ===")
bh = H1["BTCUSDT"]; bt_, bH_, bL_, bC_ = bh[:, 0], bh[:, 1], bh[:, 2], bh[:, 3]
ts_ = pd.to_datetime(bt_, unit="s"); late_ = lambda t: pd.Timestamp(t, unit="s").year >= 2025
# H1
gaps = []
for i in np.where((ts_.dayofweek == 6) & (ts_.hour == 22))[0]:
    j = int(np.searchsorted(bt_, bt_[i] - 49 * 3600))
    if j <= 0 or abs(bt_[j] - (bt_[i] - 49 * 3600)) > 1: continue
    fri = bC_[j]; sun = bC_[i]; g = sun / fri - 1
    if abs(g) < 0.002: continue
    filled = {}
    for dd in (1, 3, 5):
        k = int(np.searchsorted(bt_, bt_[i] + dd * 86400))
        seg = slice(i + 1, k); filled[dd] = bool(((bL_[seg] <= fri).any()) if g > 0 else ((bH_[seg] >= fri).any()))
    u = None
    if abs(g) >= 0.01:
        sd = -1 if g > 0 else 1; e = sun; slv = e - sd * abs(sun - fri); Rv, how, jx = walk2(bH_, bL_, bC_, i + 1, 120, sd, e, slv, fri); u = 10 * (Rv - cost(how, abs(e - slv) / e))
    gaps.append(dict(t=bt_[i], g=g, f1=filled[1], f3=filled[3], f5=filled[5], u=u))
G = pd.DataFrame(gaps)
# КОНТРОЛЬ: той самий «розрив» за 49 год, але в будні (ср 22:00 проти пн 21:00) — щоб відрізнити справжній ефект CME від звичайного блукання ціни
ctrl = []
for i in np.where((ts_.dayofweek == 2) & (ts_.hour == 22))[0]:
    j = int(np.searchsorted(bt_, bt_[i] - 49 * 3600))
    if j <= 0 or abs(bt_[j] - (bt_[i] - 49 * 3600)) > 1: continue
    g = bC_[i] / bC_[j] - 1
    if abs(g) < 0.002: continue
    k = int(np.searchsorted(bt_, bt_[i] + 3 * 86400)); seg = slice(i + 1, k)
    ctrl.append(dict(g=g, f3=bool((bL_[seg] <= bC_[j]).any() if g > 0 else (bH_[seg] >= bC_[j]).any())))
CT = pd.DataFrame(ctrl)
if len(G):
    G["late"] = [late_(t) for t in G.t]
    for lo_, hi_ in ((0.002, 0.01), (0.01, 0.03), (0.03, 1)):
        x = G[(G.g.abs() >= lo_) & (G.g.abs() < hi_)]
        cx = CT[(CT.g.abs() >= lo_) & (CT.g.abs() < hi_)] if len(CT) else CT
        if len(x): pr(f"  H1 розрив CME {100*lo_:.1f}–{100*hi_:.0f}%: {len(x)} тижнів · закрився за 1 день {100*x.f1.mean():.0f}% · за 3 дні {100*x.f3.mean():.0f}% · за 5 днів {100*x.f5.mean():.0f}% │ КОНТРОЛЬ (будні) за 3 дні {100*cx.f3.mean() if len(cx) else float('nan'):.0f}% ({len(cx)})")
    tr = G[G.u.notna()]
    if len(tr): pr(f"     угода на закриття розриву ≥1%: {len(tr)} · ${tr.u.mean():+.2f}/угоду · у плюсі {100*(tr.u > 0).mean():.0f}% · 2022–24 ${tr[~tr.late].u.mean():+.2f} / 2025–26 ${tr[tr.late].u.mean():+.2f}")
# H2
ex = []
for (y, m), g in pd.DataFrame({"t": bt_, "c": bC_}).assign(y=ts_.year, m=ts_.month).groupby(["y", "m"]):
    fr_ = ts_[(ts_.year == y) & (ts_.month == m) & (ts_.dayofweek == 4) & (ts_.hour == 8)]
    if not len(fr_): continue
    te = fr_.max().timestamp(); k = int(np.searchsorted(bt_, te))
    a = int(np.searchsorted(bt_, te - 4 * 86400)); b = int(np.searchsorted(bt_, te + 3 * 86400))
    if b >= len(bC_) or a <= 0: continue
    ex.append(dict(t=te, pre=bC_[k] / bC_[a] - 1, post=bC_[b] / bC_[k] - 1))
X_ = pd.DataFrame(ex)
if len(X_):
    rev = (np.sign(X_.pre) != np.sign(X_.post)).mean()
    pr(f"  H2 експірація: {len(X_)} місяців · рух за 4 дні ДО {100*X_.pre.mean():+.2f}% · за 3 дні ПІСЛЯ {100*X_.post.mean():+.2f}% · розворот після {100*rev:.0f}% · |ДО|>3% → розворот {100*(np.sign(X_[X_.pre.abs() > .03].pre) != np.sign(X_[X_.pre.abs() > .03].post)).mean():.0f}% ({(X_.pre.abs() > .03).sum()})")
# H3
r1 = pd.Series(bC_).pct_change().to_numpy(); hr = ts_.hour.to_numpy()
pr("  H3 рух BTC за годину (%), середнє [2022–24 / 2025–26]: " + " · ".join(f"{h}:00 {100*np.nanmean(r1[(hr == h) & (ts_.year <= 2024)]):+.3f}/{100*np.nanmean(r1[(hr == h) & (ts_.year >= 2025)]):+.3f}" for h in range(24)))
# H4
dc = pd.DataFrame({s: pd.Series(a[:, 3], index=(a[:, 0] // 86400).astype(int)).groupby(level=0).last() for s, a in H1.items() if s != "BTCUSDT"})
br_ = (dc > dc.rolling(20).mean()).sum(axis=1) / dc.notna().sum(axis=1)
bd_ = BD.reindex(dc.index); hi20 = bd_.rolling(20).max(); lo20 = bd_.rolling(20).min(); f5 = bd_.shift(-5) / bd_ - 1
nar = (bd_ >= hi20) & (br_ < 0.4); hid = (bd_ <= lo20) & (br_ > 0.4)
for nm, m in (("BTC на 20-денному максимумі, але над MA20 < 40% монет", nar), ("BTC на 20-денному максимумі, над MA20 ≥ 40%", (bd_ >= hi20) & ~nar), ("BTC на 20-денному мінімумі, але над MA20 > 40% монет", hid), ("BTC на мінімумі, над MA20 ≤ 40%", (bd_ <= lo20) & ~hid)):
    x = f5[m].dropna(); yrs = pd.to_datetime(x.index * 86400, unit="s").year
    if len(x): pr(f"  H4 {nm}: {len(x)} днів · BTC за 5 днів {100*x.mean():+.2f}% · вгору {100*(x > 0).mean():.0f}% · [2022–24 {100*x[yrs <= 2024].mean():+.2f}% / 2025–26 {100*x[yrs >= 2025].mean():+.2f}%]")
# H5
eth = dc.get("ETHUSDT")
if eth is not None:
    rat = (eth / bd_).pct_change(3); alts = dc.drop(columns=[c_ for c_ in ("ETHUSDT",) if c_ in dc.columns]); fwd = (alts.shift(-3) / alts - 1).mean(axis=1)
    q = rat.quantile([.2, .8])
    for nm, m in (("ETH/BTC за 3 дні у верхніх 20%", rat >= q.iloc[1]), ("у нижніх 20%", rat <= q.iloc[0]), ("решта", (rat > q.iloc[0]) & (rat < q.iloc[1]))):
        x = fwd[m].dropna(); yrs = pd.to_datetime(x.index * 86400, unit="s").year
        pr(f"  H5 {nm}: альти за наступні 3 дні {100*x.mean():+.2f}% [2022–24 {100*x[yrs <= 2024].mean():+.2f}% / 2025–26 {100*x[yrs >= 2025].mean():+.2f}%] ({len(x)})")
# H6
dd_ = pd.to_datetime(bd_.index * 86400, unit="s"); r1d = bd_.pct_change()
for nm, m in (("перші 3 дні місяця", dd_.day <= 3), ("останні 3 дні", dd_.is_month_end | (dd_ + pd.Timedelta(days=1)).is_month_end | (dd_ + pd.Timedelta(days=2)).is_month_end), ("решта", (dd_.day > 3))):
    x = r1d[np.asarray(m)].dropna(); yrs = pd.to_datetime(x.index * 86400, unit="s").year
    pr(f"  H6 {nm}: BTC за день {100*x.mean():+.3f}% · вгору {100*(x > 0).mean():.0f}% [2022–24 {100*x[yrs <= 2024].mean():+.3f}% / 2025–26 {100*x[yrs >= 2025].mean():+.3f}%]")

# ---------- H5 НА НАШИХ УГОДАХ: ETH/BTC за 3 дні як підказка (10.12.2026) ----------
# Записано ДО запуску. v28: коли ETH/BTC за 3 дні у нижніх 20% → альти за 3 дні +1,12% (обидва періоди плюс); у верхніх 20% → −0,32%.
# Перевіряємо на наших угодах (кроки 1–4 + R7–R9, 2024–26): LONG і SHORT по альтах (не BTC/ETH) за кошиками ETH/BTC (вчорашнє закриття, межі — з усієї історії).
pr("\n=== H5 НА НАШИХ УГОДАХ: ETH/BTC за 3 дні ===")
if eth is not None:
    qq = rat.quantile([.2, .8]); b5 = base[~base.sym.isin(["BTCUSDT", "ETHUSDT"])].copy()
    b5["eb"] = [rat.get(int(t // 86400) - 1, np.nan) for t in b5.t_in]; b5 = b5[b5.eb.notna()]
    b5["k"] = np.where(b5.eb <= qq.iloc[0], "ETH/BTC різко впав (нижні 20%)", np.where(b5.eb >= qq.iloc[1], "ETH/BTC різко виріс (верхні 20%)", "решта"))
    for sd in (1, -1):
        g0 = b5[b5.side == sd]
        pr(f"  {'LONG' if sd > 0 else 'SHORT'} по альтах: " + " · ".join(f"{k} {len(x)} ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% [{x[x.yr == 2024].u.mean():+.2f}/{x[x.yr >= 2025].u.mean():+.2f}]" for k, x in g0.groupby("k")))

# ---------- НЕОЧЕВИДНІ ЗАКОНОМІРНОСТІ НА АЛЬТАХ (10.12.2026, власниця: «а як себе інші монети ведуть — нам цікаві саме альти») ----------
# Записано ДО запуску. Ті самі перевірки H1–H6, але на всіх альтах СВІНГу (годинні, 2022–26), разом по всіх монетах, з контролем.
pr("\n=== НЕОЧЕВИДНІ ЗАКОНОМІРНОСТІ НА АЛЬТАХ (усі монети СВІНГу разом) ===")
AG, AC, AX, AH, AM = [], [], [], [], []
btc_ts = pd.to_datetime(bt_, unit="s")
for s, a in H1.items():
    if s in ("BTCUSDT",) or len(a) < 2000: continue
    t, H_, L_, C_ = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; ts = pd.to_datetime(t, unit="s")
    # A-H1 розрив вихідних (пт 21:00 → нд 22:00) і контроль (пн 21:00 → ср 22:00)
    for dow, out in ((6, AG), (2, AC)):
        for i in np.where((ts.dayofweek == dow) & (ts.hour == 22))[0]:
            j = int(np.searchsorted(t, t[i] - 49 * 3600))
            if j <= 0 or abs(t[j] - (t[i] - 49 * 3600)) > 1: continue
            g = C_[i] / C_[j] - 1
            if abs(g) < 0.01: continue
            k = int(np.searchsorted(t, t[i] + 3 * 86400)); seg = slice(i + 1, k)
            out.append(dict(g=abs(g), f3=bool((L_[seg] <= C_[j]).any() if g > 0 else (H_[seg] >= C_[j]).any()), y=ts[i].year))
    # A-H2 експірація
    for (y, m), _ in pd.DataFrame({"y": ts.year, "m": ts.month}).drop_duplicates().groupby(["y", "m"]):
        fr_ = ts[(ts.year == y) & (ts.month == m) & (ts.dayofweek == 4) & (ts.hour == 8)]
        if not len(fr_): continue
        te = fr_.max().timestamp(); k = int(np.searchsorted(t, te)); a_ = int(np.searchsorted(t, te - 4 * 86400)); b_ = int(np.searchsorted(t, te + 3 * 86400))
        if b_ >= len(C_) or a_ <= 0: continue
        AX.append(dict(pre=C_[k] / C_[a_] - 1, post=C_[b_] / C_[k] - 1, y=y))
    # A-H3 години
    r1a = np.r_[np.nan, C_[1:] / C_[:-1] - 1]; AH.append(pd.DataFrame({"h": ts.hour, "y": ts.year, "r": r1a}))
    # A-H6 місяць
    dser = pd.Series(C_, index=(t // 86400).astype(int)).groupby(level=0).last(); dd2 = pd.to_datetime(dser.index * 86400, unit="s")
    AM.append(pd.DataFrame({"r": dser.pct_change().to_numpy(), "day": dd2.day, "end": (dd2 + pd.Timedelta(days=3)).month != dd2.month, "y": dd2.year}))
G2, C2_ = pd.DataFrame(AG), pd.DataFrame(AC)
for lo_, hi_ in ((0.01, 0.03), (0.03, 0.06), (0.06, 1)):
    x = G2[(G2.g >= lo_) & (G2.g < hi_)]; cx = C2_[(C2_.g >= lo_) & (C2_.g < hi_)]
    if len(x): pr(f"  H1 альти: рух за вихідні {100*lo_:.0f}–{100*hi_:.0f}%: {len(x)} випадків · повернулись за 3 дні {100*x.f3.mean():.0f}% [2022–24 {100*x[x.y <= 2024].f3.mean():.0f}% / 2025–26 {100*x[x.y >= 2025].f3.mean():.0f}%] │ КОНТРОЛЬ будні {100*cx.f3.mean():.0f}% ({len(cx)})")
X2 = pd.DataFrame(AX)
if len(X2):
    big = X2[X2.pre.abs() > .08]
    pr(f"  H2 альти, експірація: {len(X2)} випадків · ДО {100*X2.pre.mean():+.2f}% · ПІСЛЯ {100*X2.post.mean():+.2f}% · розворот {100*(np.sign(X2.pre) != np.sign(X2.post)).mean():.0f}% · якщо ДО >8%: розворот {100*(np.sign(big.pre) != np.sign(big.post)).mean():.0f}% ({len(big)})")
H3a = pd.concat(AH, ignore_index=True)
pr("  H3 альти, рух за годину (%) [2022–24 / 2025–26]: " + " · ".join(f"{h}:00 {100*H3a[(H3a.h == h) & (H3a.y <= 2024)].r.mean():+.3f}/{100*H3a[(H3a.h == h) & (H3a.y >= 2025)].r.mean():+.3f}" for h in range(24)))
M2 = pd.concat(AM, ignore_index=True).dropna()
for nm, m in (("перші 3 дні місяця", M2.day <= 3), ("останні 3 дні", M2.end), ("решта", (M2.day > 3) & ~M2.end)):
    x = M2[m]; pr(f"  H6 альти, {nm}: за день {100*x.r.mean():+.3f}% · вгору {100*(x.r > 0).mean():.0f}% [2022–24 {100*x[x.y <= 2024].r.mean():+.3f}% / 2025–26 {100*x[x.y >= 2025].r.mean():+.3f}%]")
# H7 альти після розриву CME самого BTC: якщо BTC за вихідні виріс/впав ≥1% — що роблять альти з нд 22:00 до ср 22:00 (у середньому по всіх)
if len(G):
    rows_ = []
    for r in G.itertuples():
        if abs(r.g) < 0.01: continue
        t0 = r.t; mv = []
        for s, a in H1.items():
            if s == "BTCUSDT": continue
            t = a[:, 0]; i = int(np.searchsorted(t, t0)); k = int(np.searchsorted(t, t0 + 3 * 86400))
            if i < len(t) and k < len(t) and abs(t[i] - t0) < 3601: mv.append(a[k, 3] / a[i, 3] - 1)
        if mv: rows_.append(dict(g=r.g, alt=np.mean(mv), y=pd.Timestamp(t0, unit="s").year))
    R7_ = pd.DataFrame(rows_)
    for nm, m in (("BTC за вихідні виріс ≥1%", R7_.g > 0), ("BTC за вихідні впав ≥1%", R7_.g < 0)):
        x = R7_[m]; pr(f"  H7 {nm}: альти за наступні 3 дні {100*x.alt.mean():+.2f}% · вниз у {100*(x.alt < 0).mean():.0f}% тижнів [2022–24 {100*x[x.y <= 2024].alt.mean():+.2f}% / 2025–26 {100*x[x.y >= 2025].alt.mean():+.2f}%] ({len(x)})")

# ---------- «ВИХІДНІ ПОВЕРТАЮТЬСЯ» ЯК УГОДА НА АЛЬТАХ (10.12.2026) ----------
# Записано ДО запуску. v30: рух альту за вихідні (пт 21:00 → нд 22:00 UTC) повертається частіше, ніж такий самий рух у будні (3–6%: 62% проти 51%; 6%+: 34% проти 24%), в обох періодах.
# Угода: нд 22:00 вхід проти руху вихідних, ціль = ціна пт 21:00, стоп = за екстремумом вихідних + 0,25 руху, до 3 днів. Кошики руху 3–6% / 6–12% / 12%+; окремо коли BTC за вихідні рухався в той самий бік ≥1% чи ні.
pr("\n=== «ВИХІДНІ ПОВЕРТАЮТЬСЯ»: угода проти руху альту за вихідні ===")
WK = []
for s, a in H1.items():
    if s in ("BTCUSDT",) or len(a) < 2000: continue
    t, H_, L_, C_ = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; ts = pd.to_datetime(t, unit="s")
    for i in np.where((ts.dayofweek == 6) & (ts.hour == 22))[0]:
        j = int(np.searchsorted(t, t[i] - 49 * 3600))
        if j <= 0 or abs(t[j] - (t[i] - 49 * 3600)) > 1 or i + 2 >= len(C_): continue
        g = C_[i] / C_[j] - 1
        if abs(g) < 0.03: continue
        sd = -1 if g > 0 else 1; e = C_[i]; ext = H_[j:i + 1].max() if g > 0 else L_[j:i + 1].min()
        slv = ext - sd * 0.25 * abs(C_[i] - C_[j]); tpv = C_[j]
        if sd * (e - slv) <= 0 or sd * (tpv - e) <= 0: continue
        rp = abs(e - slv) / e
        if rp < 0.003: continue
        Rv, how, jx = walk2(H_, L_, C_, i + 1, 72, sd, e, slv, tpv)
        k_ = int(np.searchsorted(bt_, t[i])); kb = int(np.searchsorted(bt_, t[j]))
        bg = (bC_[k_] / bC_[kb] - 1) if (k_ < len(bC_) and kb < len(bC_)) else 0.0
        WK.append(dict(s=s, g=abs(g), up=g > 0, btc_same=(np.sign(bg) == np.sign(g)) and abs(bg) >= 0.01, y=ts[i].year, u=10 * (Rv - cost(how, rp))))
W_ = pd.DataFrame(WK)
if len(W_):
    F2 = lambda z: f"{len(z)} угод · ${z.u.mean():+.2f} · у плюсі {100*(z.u > 0).mean():.0f}% [2022–24 {z[z.y <= 2024].u.mean():+.2f} / 2025–26 {z[z.y >= 2025].u.mean():+.2f}]" if len(z) else "—"
    pr(f"  усі (рух ≥3%): {F2(W_)} · ≈{len(W_) / 250:.1f} на тиждень")
    for lo_, hi_ in ((0.03, 0.06), (0.06, 0.12), (0.12, 9)):
        pr(f"   рух {int(100*lo_)}–{int(100*hi_) if hi_ < 9 else '∞'}%: {F2(W_[(W_.g >= lo_) & (W_.g < hi_)])}")
    pr(f"   альт виріс → SHORT: {F2(W_[W_.up])} · альт впав → LONG: {F2(W_[~W_.up])}")
    pr(f"   BTC за вихідні рухався туди ж ≥1%: {F2(W_[W_.btc_same])} · BTC стояв або навпаки: {F2(W_[~W_.btc_same])}")

# ---------- ETH/BTC ЯК «ВІДКРИВАЧ»: чи можна НАДСИЛАТИ зараз заблоковані LONG по альтах (10.12.2026, власниця: «чи стане сигналів більше?») ----------
# Записано ДО запуску. Заблоковані LONG (не надсилаються): СВІНГ у пн/вт/сб/нд без пачки; R9 (BTC під MA50, MA20 росте); СВІНГ-болінджер у боковику.
# Якщо в день входу ETH/BTC за 3 дні у нижніх 20% — чи вони прибуткові? Скільки додаткових сигналів на місяць? 2024–26, усі види.
pr("\n=== ETH/BTC ЯК ВІДКРИВАЧ ЗАБЛОКОВАНИХ LONG ===")
if eth is not None:
    D = ALL[ALL.t_in >= pd.Timestamp("2024-01-01").timestamp()].reset_index(drop=True)
    D = D[~D.sym.isin(["BTCUSDT", "ETHUSDT"])].copy(); D["n"] = D["n"].fillna(0)
    D["eb"] = [rat.get(int(t // 86400) - 1, np.nan) for t in D.t_in]; D["low"] = D.eb <= qq.iloc[0]
    D["yr"] = pd.to_datetime(D.t_in, unit="s").dt.year; mon = (D.t_in.max() - D.t_in.min()) / 86400 / 30.4
    I = [ind(t) for t in D.t_in]; D["rally"] = [bool(i) and i["MA20 росте, ціна під MA50"] == "так" for i in I]
    isfl = np.array([regime3(t) == "боковик" for t in D.t_in])
    cats = {"СВІНГ LONG пн/вт/сб/нд без пачки": (D.src == "СВІНГ") & (D.side > 0) & ~D.flip.astype(bool) & ~D.dow.isin([2, 3, 4]) & (D.n < 10),
            "LONG під R9 (відскок під MA50)": (D.side > 0) & D.rally,
            "СВІНГ-болінджер LONG у боковику": (D.src == "СВІНГ") & (D.side > 0) & (D.sig.astype(str) == "boll") & isfl}
    for nm, m in cats.items():
        for lab_, mm in (("ETH/BTC різко впав", m & D.low), ("решта часу", m & ~D.low)):
            x = D[mm]
            if len(x): pr(f"  {nm} · {lab_}: {len(x)} угод (≈{len(x)/mon:.1f}/міс.) · ${x.u.mean():+.2f} · у плюсі {100*(x.u > 0).mean():.0f}% [2024 {x[x.yr == 2024].u.mean():+.2f} / 2025–26 {x[x.yr >= 2025].u.mean():+.2f}]")

# ---------- ВІДКРИВАЧ НА РАХУНКУ: прибуток, падіння, сигнали на день (10.12.2026, власниця: «по грошах: прибуток, збиток, просадка») ----------
pr("\n=== ВІДКРИВАЧ ETH/BTC НА РАХУНКУ (2024–26, $10, старт $4 000) ===")
if eth is not None:
    def acct(d_):
        o = d_.sort_values("t_out"); eq = 4000 + o.u.cumsum().to_numpy(); pk = np.maximum.accumulate(np.r_[4000, eq])[1:]
        return f"{fmt3(d_, days_)} · найгірше від рахунку {100*((eq - pk) / pk).min():.0f}% · у кінці ${eq[-1]:,.0f}".replace(",", " ")
    pr(f"  як зараз: {acct(base)}")
    allu = []
    for nm, m in cats.items():
        add_ = D[m & D.low]; allu.append(add_)
        pr(f"  + відкрити «{nm}» при ETH/BTC різко впав ({len(add_)} угод): {acct(pd.concat([base, add_], ignore_index=True))}")
    add_ = pd.concat(allu, ignore_index=True).drop_duplicates(subset=["t_in", "sym", "side", "src"])
    pr(f"  + відкрити ВСІ три ({len(add_)} угод): {acct(pd.concat([base, add_], ignore_index=True))}")

# ---------- НЕПЕРЕВІРЕНЕ v34 (10.12.2026, власниця: «шукай те, що ми ще не перевіряли») ----------
# Записано ДО запуску. На наших угодах (base, 2024–26). Вибір кошика на 2024 → перевірка 2025–26.
#  U1 «круглі числа»: вхід у межах 0,5% від круглої ціни (1/2/5 × 10^k) — там стоять заявки натовпу.
#  U2 «що було з попередньою угодою на цій монеті в цей бік за 10 днів»: виграш / програш / не було.
#  U3 «бета монети до BTC за 60 днів»: низька / середня / висока (як сильно монета повторює BTC).
#  U4 «альтсезон»: медіана альтів за 7 днів мінус BTC за 7 днів (альти сильніші / рівно / слабші).
#  U5 «сплеск обсягу» (лише СВІНГ, volx) і «ширина стопу» (risk_pct) — кошики.
#  U6 «ціна монети»: дешеві (< $0,1) / середні / дорогі (> $10) — дрібні монети рухаються інакше.
pr("\n=== НЕПЕРЕВІРЕНЕ v34 ===")
U = base.copy().sort_values("t_in").reset_index(drop=True)
def ent_px(r):
    sy = getattr(r, "sym", None)
    if not isinstance(sy, str) or sy not in C4: return np.nan
    c = C4[sy]; b = int(r.t_in // 14400 * 14400) - 14400
    return c.get(b, np.nan)
U["px"] = [ent_px(r) for r in U.itertuples()]
def roundness(p):
    if not np.isfinite(p) or p <= 0: return "—"
    k = 10 ** np.floor(np.log10(p)); levels = [m * k for m in (1, 2, 2.5, 5, 10)]
    return "біля круглої" if min(abs(p / L - 1) for L in levels) <= 0.005 else "ні"
U["U1"] = [roundness(p) for p in U.px]
prev = []
last = {}
for r in U.itertuples():
    key = (r.sym, r.side); x = last.get(key)
    prev.append("не було" if (x is None or r.t_in - x[0] > 10 * 86400 or x[0] > r.t_in) else ("попередня в плюсі" if x[1] > 0 else "попередня в мінусі"))
    if isinstance(r.sym, str): last[key] = (r.t_out, r.u)
U["U2"] = prev
dcl = dc.copy(); rr_ = dcl.pct_change(); rb_ = bd_.pct_change()
beta_ = rr_.rolling(60).cov(rb_).div(rb_.rolling(60).var(), axis=0)
def bucket_beta(r):
    sy = getattr(r, "sym", None); d = int(r.t_in // 86400) - 1
    if not isinstance(sy, str) or sy not in beta_.columns or d not in beta_.index: return "—"
    b = beta_.at[d, sy]
    return "—" if not np.isfinite(b) else ("низька <0,8" if b < 0.8 else ("висока >1,3" if b > 1.3 else "середня"))
U["U3"] = [bucket_beta(r) for r in U.itertuples()]
alt7 = (dcl / dcl.shift(7) - 1).median(axis=1) - (bd_ / bd_.shift(7) - 1)
U["U4"] = [("альти сильніші >+3%" if v > 0.03 else ("альти слабші <−3%" if v < -0.03 else "рівно")) if np.isfinite(v := alt7.get(int(t // 86400) - 1, np.nan)) else "—" for t in U.t_in]
U["U5v"] = np.where(U.src == "СВІНГ", pd.cut(U.volx, [-1, 1.0, 1.5, 2.5, 1e9], labels=["обсяг <1", "1–1,5", "1,5–2,5", ">2,5"]).astype(str), "—")
U["U5r"] = np.where(U.src == "СВІНГ", pd.cut(U.risk_pct, [-1, 0.05, 0.08, 0.12, 9], labels=["стоп <5%", "5–8%", "8–12%", ">12%"]).astype(str), "—")
U["U6"] = [("—" if not np.isfinite(p) else ("дешева <$0,1" if p < 0.1 else ("дорога >$10" if p > 10 else "середня"))) for p in U.px]
for col, nm in (("U1", "U1 круглі числа"), ("U2", "U2 попередня угода"), ("U3", "U3 бета до BTC"), ("U4", "U4 альтсезон"), ("U5v", "U5 сплеск обсягу (СВІНГ)"), ("U5r", "U5 ширина стопу (СВІНГ)"), ("U6", "U6 ціна монети")):
    for sd in (1, -1):
        g0 = U[(U.side == sd) & (U[col] != "—")]
        pr(f"  {nm} · {'LONG' if sd > 0 else 'SHORT'}: " + " · ".join(f"{k} {len(x)} ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% [{x[x.yr == 2024].u.mean():+.1f}/{x[x.yr >= 2025].u.mean():+.1f}]" for k, x in g0.groupby(col) if len(x) >= 20))

# ---------- ВИБИВАННЯ СТОПІВ v35 (10.12.2026, власниця: «проколюють мінімум/максимум і ціна повертається») ----------
# Записано ДО запуску. ГІПОТЕЗА (ідея «збору стопів» — ЗОВНІШНЄ). Раніше перевірено: ІНТРАДЕЙ (stophunt), входи на H1/H4/M15 (sweep, spring) — збиткові.
# Нове тут: S1 стопи СВІНГУ — як часто «вибило і пішло», де стоїть стоп відносно очевидного рівня, стоп за рівнем ($10 ризик, ціль та сама ціна);
#           S2 збір стопів на ДЕННИХ свічках (прокол 20/60-денного мінімуму/максимуму і закриття назад), контроль — пробій;
#           S3 фільтр наших угод: чи був перед входом прокол на нашу/проти нашої сторони; S4 коли вибиває (година, вихідні).
pr("\n=== ВИБИВАННЯ СТОПІВ v35 ===")
SWr = pd.read_csv(sys.argv[1]); SWr["t_in"] = SWr.ts + 14400; srows = []
for s, G in SWr.groupby("sym"):
    if s not in H1 or s not in B4: continue
    a = H1[s]; t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; t4, h4, l4, c4 = B4[s]
    for q in G.itertuples():
        i = int(np.searchsorted(t, q.t_in))
        if i < 1 or i + 2 >= len(t) or abs(t[i] - q.t_in) > 60: continue
        sd = int(q.side); e = c[i - 1]; R = e * q.risk_pct; sl = e - sd * R; tp = e + sd * 6 * R; end = min(len(c), i + 240)
        Rv, how, jx = walk2(h, l, c, i, 240, sd, e, sl, tp)
        wick = tpa = np.nan; hr = dw = -1
        if how == "sl":
            wick = float(any(((c[k] > sl) if sd > 0 else (c[k] < sl)) for k in range(jx, min(end, jx + 3))))
            tpa = float(any(((h[k] >= tp) if sd > 0 else (l[k] <= tp)) for k in range(jx, end)))
            hr = int(t[jx] // 3600 % 24); dw = int(pd.Timestamp(t[jx], unit="s").day_of_week)
        k4 = int(np.searchsorted(t4, q.t_in - 14400, side="right"))
        if k4 < 21: continue
        lvl = l4[k4 - 20:k4].min() if sd > 0 else h4[k4 - 20:k4].max()
        g = sd * (lvl - sl) / e * 100
        out = dict(yr=int(pd.Timestamp(q.t_in, unit="s").year), side=sd, how=how, u=10 * (Rv - cost(how, q.risk_pct)), wick=wick, tpa=tpa, hr=hr, dw=dw, g=g)
        for nm, pad in (("w05", 0.005), ("w15", 0.015)):
            sl2 = lvl * (1 - sd * pad)
            if sd * (sl - sl2) <= 0 or g > 3: out[nm] = out["u"]; continue
            rp2 = abs(e - sl2) / e
            if rp2 > 2.5 * q.risk_pct: out[nm] = np.nan; continue
            R2, h2, _ = walk2(h, l, c, i, 240, sd, e, sl2, tp); out[nm] = 10 * (R2 - cost(h2, rp2))
        srows.append(out)
S1 = pd.DataFrame(srows); st = S1[S1.how == "sl"]
pr(f"S1 СВІНГ: угод {len(S1)}, стопів {len(st)} ({100*len(st)/len(S1):.0f}%). Із стопів: свічка закрилась назад за стопом протягом 3 год — {100*st.wick.mean():.0f}%; ціна потім таки дійшла до цілі — {100*st.tpa.mean():.0f}%")
S1["gb"] = pd.cut(S1.g, [-99, 0, 0.5, 1.5, 3, 99], labels=["стоп ПЕРЕД рівнем", "за рівнем 0–0,5%", "0,5–1,5%", "1,5–3%", ">3% далеко"])
for k, x in S1.groupby("gb", observed=True):
    sx = x[x.how == "sl"]
    pr(f"  {k}: {len(x)} угод ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% · стопів {100*len(sx)/len(x):.0f}%, з них «вибило і пішло до цілі» {100*sx.tpa.mean():.0f}% · роки " + " ".join(f"{y}:{x[x.yr == y].u.sum():+.0f}" for y in sorted(x.yr.unique())))
for nm, lab in (("u", "як зараз"), ("w05", "стоп за рівнем +0,5%"), ("w15", "стоп за рівнем +1,5%")):
    x = S1.dropna(subset=[nm]); pr(f"  ВАРІАНТ {lab}: {len(x)} угод ${x[nm].mean():+.2f} {100*(x[nm] > 0).mean():.0f}% сума ${x[nm].sum():+,.0f} · 2022–24 ${x[x.yr <= 2024][nm].sum():+,.0f} · 2025–26 ${x[x.yr >= 2025][nm].sum():+,.0f}")
pr("  S4 коли вибиває (стопи СВІНГУ, UTC год, частка «закрилась назад»): " + " · ".join(f"{a_}-{a_+3}: {len(x)} {100*x.wick.mean():.0f}%" for a_, x in st.groupby(st.hr // 4 * 4)))
pr("  S4 день тижня стопу (0=пн): " + " · ".join(f"{d}: {len(x)} {100*x.wick.mean():.0f}% до цілі {100*x.tpa.mean():.0f}%" for d, x in st.groupby("dw")))

# S2 денні проколи
drows = []
for s, (t4, h4, l4, c4) in B4.items():
    if s == "BTCUSDT" and False: continue
    d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": h4, "l": l4, "c": c4}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    dd, dh, dl, dcc = d.index.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(); busy = -1
    tr_ = np.maximum(dh[1:], dcc[:-1]) - np.minimum(dl[1:], dcc[:-1]); atr = pd.Series(np.r_[np.nan, tr_]).rolling(14).mean().to_numpy()
    for k in range(61, len(dd) - 2):
        for L in (20, 60):
            lo, hi = dl[k - L:k].min(), dh[k - L:k].max()
            for sd, kind in ((1, "прокол вниз → LONG"), (-1, "прокол вгору → SHORT"), (-1, "КОНТРОЛЬ пробій вниз → SHORT"), (1, "КОНТРОЛЬ пробій вгору → LONG")):
                ctl = kind.startswith("КОНТРОЛЬ")
                if not ctl and sd > 0: ok = dl[k] < lo and dcc[k] > lo; ext = dl[k]
                elif not ctl: ok = dh[k] > hi and dcc[k] < hi; ext = dh[k]
                elif sd < 0: ok = dcc[k] < lo; ext = dh[k]
                else: ok = dcc[k] > hi; ext = dl[k]
                if not ok or not np.isfinite(atr[k]): continue
                e = dcc[k]; sl = ext * (1 - sd * 0.002) if not ctl else e - sd * atr[k]
                R = abs(e - sl); rp = R / e
                if rp < 0.01 or rp > 0.25: continue
                j0 = int(np.searchsorted(t4, (dd[k] + 1) * 86400))
                if j0 >= len(c4) - 2: continue
                for tg in (2, 3):
                    Rv, how, jx = walk2(h4, l4, c4, j0, 120, sd, e, sl, e + sd * tg * R)
                    drows.append(dict(sym=s, d=dd[k], L=L, kind=kind, sd=sd, tg=tg, u=10 * (Rv - cost(how, rp)), depth=abs(ext - (lo if sd > 0 else hi)) / atr[k] if not ctl else np.nan,
                                      cpos=(dcc[k] - dl[k]) / max(dh[k] - dl[k], 1e-12), btc_up=bool(BD.get(dd[k] - 1, np.nan) > BMA.get(dd[k] - 1, np.nan))))
S2 = pd.DataFrame(drows); S2["yr"] = pd.to_datetime(S2.d * 86400, unit="s").dt.year
pr(f"S2 ДЕННІ ПРОКОЛИ: монет {S2.sym.nunique()}, записів {len(S2)}; утримання до 20 діб; формат: n $/угоду виграшних [2022–24 | 2025–26]")
def s2f(x): return f"{len(x)} ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% [{x[x.yr <= 2024].u.mean():+.2f} | {x[x.yr >= 2025].u.mean():+.2f}]"
for (L, kind, tg), x in S2.groupby(["L", "kind", "tg"]):
    pr(f"  L{L} {kind} ціль {tg}R: {s2f(x)} · BTC>200: {s2f(x[x.btc_up])} · BTC<200: {s2f(x[~x.btc_up])}")
    if not kind.startswith("КОНТРОЛЬ") and tg == 3:
        pr("     глибина проколу (ATR): " + " · ".join(f"{b}: {s2f(y)}" for b, y in x.groupby(pd.cut(x.depth, [-1, 0.25, 0.75, 99], labels=["<0,25", "0,25–0,75", ">0,75"]), observed=True)))
        pr("     де закрилась доба (0 низ,1 верх): " + " · ".join(f"{b}: {s2f(y)}" for b, y in x.groupby(pd.cut(x.cpos, [-0.01, 0.33, 0.66, 1.01], labels=["низ", "середина", "верх"]), observed=True)))

# S3 фільтр наших угод: прокол на 4 год за останні 6 барів перед входом
def sweep_before(r):
    sy = getattr(r, "sym", None)
    if not isinstance(sy, str) or sy not in B4: return "—"
    t4, h4, l4, c4 = B4[sy]; k = int(np.searchsorted(t4, r.t_in - 14400, side="right"))
    if k < 30: return "—"
    fav = adv = False
    for j in range(k - 6, k):
        lo, hi = l4[j - 20:j].min(), h4[j - 20:j].max()
        if l4[j] < lo and c4[j] > lo: fav |= r.side > 0; adv |= r.side < 0
        if h4[j] > hi and c4[j] < hi: fav |= r.side < 0; adv |= r.side > 0
    return "прокол НА нашу користь" if fav and not adv else ("прокол ПРОТИ нас" if adv and not fav else ("обидва" if fav else "не було"))
V = base.copy(); V["sb"] = [sweep_before(r) for r in V.itertuples()]
for (src, sd), x in V[V.sb != "—"].groupby(["src", "side"]):
    pr(f"  S3 {src} {'LONG' if sd > 0 else 'SHORT'}: " + " · ".join(f"{k} {len(y)} ${y.u.mean():+.2f} {100*(y.u > 0).mean():.0f}% [{y[y.yr == 2024].u.mean():+.1f}/{y[y.yr >= 2025].u.mean():+.1f}]" for k, y in x.groupby("sb") if len(y) >= 15))

# ---------- v36: знахідки v34/v35 на портфель $4000 (записано ДО запуску) ----------
# A: глушити LONG, коли альти за 7 днів сильніші за BTC >3% (U4). B: ризик за бетою: LONG бета>1,3 → $5, SHORT бета>1,3 → $15 (U3).
# C: глушити СВІНГ LONG, якщо перед входом був прокол на нашу користь (S3). D: НОВИЙ сигнал «ГЛИБОКИЙ ПРОКОЛ» —
#    доба проколола 60-денний мінімум глибше 0,75 ATR і закрилась назад вище → LONG на закритті, стоп під мінімумом доби, ціль 3R, до 20 діб.
#    E: дзеркало SHORT (60-денний максимум) лише коли BTC < 200-денної. Вибір меж — по 2022–24 (v35), перевірка — 2025–26.
pr("\n=== v36 НА ПОРТФЕЛЬ $4000 ===")
P0 = U.copy(); P0["sb"] = [sweep_before(r) for r in P0.itertuples()]
def deep_sweep(sd_want, need_bear):
    out = []
    for s, (t4, h4, l4, c4) in B4.items():
        d = pd.DataFrame({"d": (t4 // 86400).astype(int), "h": h4, "l": l4, "c": c4}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        dd, dh, dl, dcc = d.index.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(); busy = -1
        tr_ = np.maximum(dh[1:], dcc[:-1]) - np.minimum(dl[1:], dcc[:-1]); atr = pd.Series(np.r_[np.nan, tr_]).rolling(14).mean().to_numpy()
        for k in range(61, len(dd) - 2):
            if not np.isfinite(atr[k]) or dd[k] <= busy: continue
            lo, hi = dl[k - 60:k].min(), dh[k - 60:k].max()
            if sd_want > 0: ok = dl[k] < lo - 0.75 * atr[k] and dcc[k] > lo; ext = dl[k]
            else: ok = dh[k] > hi + 0.75 * atr[k] and dcc[k] < hi; ext = dh[k]
            if not ok: continue
            bu = bool(BD.get(dd[k] - 1, np.nan) > BMA.get(dd[k] - 1, np.nan))
            if need_bear and bu: continue
            e = dcc[k]; sl = ext * (1 - sd_want * 0.002); R = abs(e - sl); rp = R / e
            if rp < 0.01 or rp > 0.25: continue
            j0 = int(np.searchsorted(t4, (dd[k] + 1) * 86400))
            if j0 >= len(c4) - 2: continue
            Rv, how, jx = walk2(h4, l4, c4, j0, 120, sd_want, e, sl, e + sd_want * 3 * R)
            out.append(dict(src="ГЛИБОКИЙ ПРОКОЛ", sym=s, side=sd_want, t_in=(dd[k] + 1) * 86400, t_out=t4[jx] + 14400, u=10 * (Rv - cost(how, rp)), how=how))
            busy = int((t4[jx] + 14400) // 86400)
    return pd.DataFrame(out)
DL = deep_sweep(1, False); DS = deep_sweep(-1, True)
for nm_, x in (("D глибокий прокол LONG", DL), ("E глибокий прокол SHORT (BTC<200)", DS)):
    x = x.copy(); x["yr"] = pd.to_datetime(x.t_in, unit="s").dt.year
    pr(f"  {nm_}: {len(x)} угод ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% · роки " + " ".join(f"{y}:{g.u.sum():+.0f}({len(g)})" for y, g in x.groupby("yr")))
lo_ = P0.t_in.min(); hi_ = P0.t_in.max()
DLp = DL[(DL.t_in >= lo_) & (DL.t_in <= hi_)].assign(yr=lambda z: pd.to_datetime(z.t_in, unit="s").dt.year)
DSp = DS[(DS.t_in >= lo_) & (DS.t_in <= hi_)].assign(yr=lambda z: pd.to_datetime(z.t_in, unit="s").dt.year)
mA = (P0.side > 0) & (P0.U4 == "альти сильніші >+3%")
mC = (P0.src == "СВІНГ") & (P0.side > 0) & (P0.sb == "прокол НА нашу користь")
Bw = P0.copy(); Bw["u"] = np.where((Bw.U3 == "висока >1,3") & (Bw.side > 0), Bw.u * 0.5, np.where((Bw.U3 == "висока >1,3") & (Bw.side < 0), Bw.u * 1.5, Bw.u))
def eqline(d_):
    o = d_.sort_values("t_out"); eq = 4000 + o.u.cumsum().to_numpy(); pk = np.maximum.accumulate(np.r_[4000, eq])[1:]
    return f"{fmt3(d_, days_)} · найгірше від рахунку {100*((eq - pk) / pk).min():.0f}% · у кінці ${eq[-1]:,.0f}".replace(",", " ")
cols = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]
for nm_, d_ in (("0 як зараз", P0), ("A без LONG після росту альтів", P0[~mA]), ("B ризик за бетою", Bw), ("C без СВІНГ LONG після проколу на нашу користь", P0[~mC]),
                ("D + ГЛИБОКИЙ ПРОКОЛ LONG", pd.concat([P0[cols], DLp[cols]])), ("D+E + обидва глибокі проколи", pd.concat([P0[cols], DLp[cols], DSp[cols]])),
                ("A+C+D", pd.concat([P0[~mA & ~mC][cols], DLp[cols]]))):
    pr(f"  {nm_}: {eqline(d_)}")

# ---------- v37: те саме, але поверх уже ввімкненого V3 (ризик за силою монети до BTC) ----------
pr("\n=== v37 ПОВЕРХ V3 ===")
P3 = P0.copy(); P3["rs"] = [rs30(r) for r in P3.itertuples()]
w3 = np.where((P3.side > 0) & (P3.rs > 0), .5, np.where((P3.side > 0) & (P3.rs <= 0), 1.5, 1.))
hb = (P3.U3 == "висока >1,3").to_numpy(); sh = (P3.side < 0).to_numpy()
wB = np.where(sh & hb, 1.5, w3); wBL = np.where(sh & hb, 1.5, np.where(~sh & hb, np.minimum(w3, .5), w3))
for nm_, w, m in (("V3 (як зараз у боті)", w3, None), ("V3 + A", w3, ~mA), ("V3 + C", w3, ~mC), ("V3 + A + C", w3, ~mA & ~mC),
                  ("V3 + SHORT на «стрибучій» монеті $15", wB, None), ("V3 + бета повністю (LONG стрибуча $5)", wBL, None),
                  ("V3 + A + C + SHORT стрибуча $15", wB, ~mA & ~mC)):
    d_ = P3.assign(u=P3.u * w)
    if m is not None: d_ = d_[m.to_numpy()]
    pr(f"  {nm_}: {eqline(d_)}")
    pr(f"      по роках: " + " ".join(f"{y}:{g.u.sum():+.0f}" for y, g in d_.groupby("yr")))
d_ = pd.concat([P3.assign(u=P3.u * wB)[(~mA & ~mC).to_numpy()][cols], DLp[cols]]); pr(f"  V3 + A + C + SHORT стрибуча $15 + ГЛИБОКИЙ ПРОКОЛ: {eqline(d_)}")

# ---------- v38 НЕПЕРЕВІРЕНЕ-2 (10.12.2026, власниця: «шукай далі») — записано ДО запуску ----------
# W1 учора BTC зробив великий день (|зміна| > 4%) — угода в бік руху / проти. W2 кореляція монети з BTC за 14 днів (відірвалась / звичайна / «прилипла»).
# W3 скільки НАШИХ угод у той самий бік відкрито за останні 24 год (натовп наших сигналів). W4 волатильність BTC: ATR14 / ціна у верхніх / нижніх 30% за рік.
# W5 де монета від 30-денного максимуму (глибоко внизу / посередині / біля максимуму).
pr("\n=== НЕПЕРЕВІРЕНЕ-2 v38 ===")
W = U.copy(); dB = BDD.copy(); bch = dB.c.pct_change()
W["d0"] = (W.t_in // 86400).astype(int) - 1
W["W1"] = [("—" if not np.isfinite(v := bch.get(d, np.nan)) else ("BTC учора спокійний" if abs(v) <= 0.04 else ("великий день У НАШ бік" if np.sign(v) == sd else "великий день ПРОТИ нас"))) for d, sd in zip(W.d0, W.side)]
cor14 = rr_.rolling(14).corr(rb_)
def cbin(r):
    if not isinstance(r.sym, str) or r.sym not in cor14.columns or r.d0 not in cor14.index: return "—"
    v = cor14.at[r.d0, r.sym]
    return "—" if not np.isfinite(v) else ("відірвалась <0,3" if v < 0.3 else ("прилипла >0,8" if v > 0.8 else "звичайна"))
W["W2"] = [cbin(r) for r in W.itertuples()]
tin = W.t_in.to_numpy(); sds = W.side.to_numpy(); crowd = []
for i in range(len(W)):
    m = (tin < tin[i]) & (tin >= tin[i] - 86400) & (sds == sds[i]); crowd.append(int(m.sum()))
W["W3"] = pd.cut(pd.Series(crowd), [-1, 0, 3, 10, 999], labels=["перша за добу", "1–3", "4–10", "11+"]).astype(str).to_numpy()
trB = np.maximum(dB.h, dB.c.shift(1)) - np.minimum(dB.l, dB.c.shift(1)); natr = (trB.rolling(14).mean() / dB.c); q30 = natr.rolling(365, min_periods=200).quantile(0.3); q70 = natr.rolling(365, min_periods=200).quantile(0.7)
W["W4"] = [("—" if not np.isfinite(natr.get(d, np.nan)) or not np.isfinite(q30.get(d, np.nan)) else ("BTC тихий" if natr[d] < q30[d] else ("BTC бурхливий" if natr[d] > q70[d] else "звичайно"))) for d in W.d0]
hi30 = dcl.rolling(30).max()
def w5(r):
    if not isinstance(r.sym, str) or r.sym not in hi30.columns or r.d0 not in hi30.index: return "—"
    v = dcl.at[r.d0, r.sym] / hi30.at[r.d0, r.sym] - 1
    return "—" if not np.isfinite(v) else ("біля максимуму 0…−5%" if v > -0.05 else ("−5…−20%" if v > -0.20 else "глибоко −20%+"))
W["W5"] = [w5(r) for r in W.itertuples()]
for col, nm in (("W1", "W1 великий день BTC"), ("W2", "W2 кореляція з BTC 14 дн"), ("W3", "W3 наших угод у той бік за 24 год"), ("W4", "W4 волатильність BTC"), ("W5", "W5 від 30-денного максимуму")):
    for sd in (1, -1):
        g0 = W[(W.side == sd) & (W[col] != "—")]
        pr(f"  {nm} · {'LONG' if sd > 0 else 'SHORT'}: " + " · ".join(f"{k} {len(x)} ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% [{x[x.yr == 2024].u.mean():+.1f}/{x[x.yr >= 2025].u.mean():+.1f}]" for k, x in g0.groupby(col) if len(x) >= 20))

# ---------- v39: «пачка наших угод» на портфель, поверх того, що ввімкнено 10.12 (записано ДО запуску) ----------
# База = V3 + A + C + SHORT бета $15 + ГЛИБОКИЙ ПРОКОЛ. Варіанти: угода, перед якою за 24 год уже 11+ наших угод у той самий бік → ризик ×1,5 (не більше $15);
# те саме з порогом 6+; LONG після великого дня BTC у наш бік → ×1,5. Кількість рахується по всіх надісланих угодах бази.
pr("\n=== v39 ПАЧКА НАШИХ УГОД ===")
L0 = P3.assign(w=wB)[(~mA & ~mC).to_numpy()][cols + ["w"]]; L0["u"] = L0.u * L0.w
L0 = pd.concat([L0, DLp[cols].assign(w=1.0)]).sort_values("t_in").reset_index(drop=True)
L0["yr"] = pd.to_datetime(L0.t_in, unit="s").dt.year
ti, sdx = L0.t_in.to_numpy(), L0.side.to_numpy(); L0["cr"] = [int(((ti < ti[i]) & (ti >= ti[i] - 86400) & (sdx == sdx[i])).sum()) for i in range(len(L0))]
L0["bd"] = [bch.get(int(t // 86400) - 1, np.nan) for t in L0.t_in]
def up(m):
    d_ = L0.copy(); k = np.where(m, np.minimum(d_.w * 1.5, 1.5) / d_.w, 1.0); d_["u"] = d_.u * k; return d_
for nm_, d_ in (("база (як тепер у боті)", L0), ("пачка 11+ → ×1,5", up(L0.cr >= 11)), ("пачка 6+ → ×1,5", up(L0.cr >= 6)),
                ("LONG після великого дня BTC у наш бік → ×1,5", up((L0.side > 0) & (L0.bd > 0.04))), ("обидва (11+ і великий день)", up((L0.cr >= 11) | ((L0.side > 0) & (L0.bd > 0.04))))):
    pr(f"  {nm_}: {eqline(d_)}"); pr("      по роках: " + " ".join(f"{y}:{g.u.sum():+.0f}" for y, g in d_.groupby("yr")))
for k_, g in L0.groupby(pd.cut(L0.cr, [-1, 0, 5, 10, 999], labels=["0", "1–5", "6–10", "11+"]), observed=True):
    pr(f"  пачка {k_}: {len(g)} угод ${g.u.mean():+.2f} [{g[g.yr == 2024].u.mean():+.2f}/{g[g.yr >= 2025].u.mean():+.2f}]")

# ---------- v40 НОВИНИ США (10.12.2026, власниця: скріни каналу з угодою на золоті перед CPI) — записано ДО запуску ----------
# ГІПОТЕЗА / ЗОВНІШНЄ. Дати — з офіційних сторінок bls.gov і federalreserve.gov (scripts/news_dates.py). Чого нема у файлі — не підтверджено, не рахуємо.
# N1 як рухається BTC у 2 год після новини проти тих самих годин у звичайні дні; чи продовжується перший рух наступні 24 год.
# N2 угода на новині: вхід на закритті другої години після виходу новини — ЗА рухом або ПРОТИ руху; стоп за краєм цих 2 год, ціль 2R, до 24 год. Контроль — ті самі години в дні без новин.
# N3 наші угоди (набір як тепер у боті), відкриті за 0–24 год ДО новини (тримаємо через новину) / 0–24 год ПІСЛЯ / без новин.
pr("\n=== v40 НОВИНИ США ===")
NP = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "data", "us_news_dates.csv")
NW = pd.read_csv(NP) if os.path.exists(NP) and os.path.getsize(NP) > 40 else pd.DataFrame(columns=["kind", "date", "ts_utc", "source"])
pr("  подій: " + (", ".join(f"{k} {len(g)} ({g.date.min()}…{g.date.max()})" for k, g in NW.groupby("kind")) if len(NW) else "0 — сторінки не завантажились"))
if len(NW):
    ev_ts = NW.ts_utc.to_numpy(int); ev_k = NW.kind.to_numpy()
    evdays = set((ev_ts // 86400).tolist()) | set((ev_ts // 86400 - 1).tolist()) | set((ev_ts // 86400 + 1).tolist())
    def reaction(a, t0):
        t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; i0 = int(np.searchsorted(t, t0, side="right")) - 1
        if i0 < 1 or i0 + 26 >= len(t) or t0 - t[i0] >= 3600: return None
        o = c[i0 - 1]; e = c[i0 + 1]; mv = e / o - 1; hi = max(h[i0], h[i0 + 1]); lo = min(l[i0], l[i0 + 1])
        return i0, mv, e, hi, lo, c[i0 + 25] / e - 1
    b = H1["BTCUSDT"]
    nrs = [(k, reaction(b, int(x))) for k, x in zip(ev_k, ev_ts)]; nrs = [(k, r) for k, r in nrs if r]
    for kind in sorted(set(k for k, _ in nrs)) + ["УСІ"]:
        rr = [r for k, r in nrs if kind == "УСІ" or k == kind]
        hrs = sorted(set(int(x) % 86400 for k, x in zip(ev_k, ev_ts) if kind == "УСІ" or k == kind))
        ctl = []
        for d in range(int(b[0, 0] // 86400) + 2, int(b[-1, 0] // 86400) - 2):
            if d in evdays or pd.Timestamp(d * 86400, unit="s").dayofweek >= 5: continue
            for hs in hrs[:2]:
                r_ = reaction(b, d * 86400 + hs)
                if r_: ctl.append(r_)
        f = lambda L: (np.mean([abs(x[1]) for x in L]) * 100, 100 * np.mean([np.sign(x[1]) == np.sign(x[5]) for x in L if x[1] != 0]))
        a1, c1 = f(rr); a0, c0 = f(ctl)
        pr(f"  N1 {kind}: {len(rr)} подій · BTC за 2 год рухається в середньому на {a1:.2f}% (звичайні дні {a0:.2f}%) · перший рух продовжився наступні 24 год у {c1:.0f}% (звичайні {c0:.0f}%)")
    def trade(a, r, mode):
        i0, mv, e, hi, lo, _ = r; t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
        if mv == 0: return None
        sd = int(np.sign(mv)) * (1 if mode == "ЗА" else -1); sl = (lo * 0.999) if sd > 0 else (hi * 1.001); rp = abs(e - sl) / e
        if not (0.002 <= rp <= 0.10): return None
        Rv, how, jx = walk2(h, l, c, i0 + 2, 24, sd, e, sl, e + sd * 2 * abs(e - sl)); return 10 * (Rv - cost(how, rp))
    out = []
    for s, a in H1.items():
        grp = "BTC/ETH" if s in ("BTCUSDT", "ETHUSDT") else "альти"
        for k, x in zip(ev_k, ev_ts):
            r = reaction(a, int(x))
            if not r: continue
            for mode in ("ЗА", "ПРОТИ"):
                u = trade(a, r, mode)
                if u is not None: out.append(dict(kind=k, mode=mode, grp=grp, yr=pd.Timestamp(int(x), unit="s").year, u=u, ctl=False))
        for d in range(int(a[0, 0] // 86400) + 2, int(a[-1, 0] // 86400) - 2, 3):           # контроль: кожен 3-й будній день без новин, 12:30 і 13:30 UTC
            if d in evdays or pd.Timestamp(d * 86400, unit="s").dayofweek >= 5: continue
            for hs in (45000, 48600):
                r = reaction(a, d * 86400 + hs)
                if not r: continue
                for mode in ("ЗА", "ПРОТИ"):
                    u = trade(a, r, mode)
                    if u is not None: out.append(dict(kind="КОНТРОЛЬ", mode=mode, grp=grp, yr=pd.Timestamp(d * 86400, unit="s").year, u=u, ctl=True))
    NT = pd.DataFrame(out)
    for (k, mode, grp), g in NT.groupby(["kind", "mode", "grp"]):
        pr(f"  N2 {k} · {mode} рухом · {grp}: {len(g)} угод ${g.u.mean():+.2f} {100*(g.u > 0).mean():.0f}% [2022–24 {g[g.yr <= 2024].u.mean():+.2f} | 2025–26 {g[g.yr >= 2025].u.mean():+.2f}]")
    def ntag(t):
        dlt = ev_ts - t
        if ((dlt > 0) & (dlt <= 86400)).any(): return "новина в наступні 24 год"
        if ((dlt <= 0) & (dlt > -86400)).any(): return "новина за останні 24 год"
        return "без новин"
    L0["nw"] = [ntag(t) for t in L0.t_in]
    for (src, sd), g in L0.groupby(["src", "side"]):
        pr(f"  N3 {src} {'LONG' if sd > 0 else 'SHORT'}: " + " · ".join(f"{k} {len(x)} ${x.u.mean():+.2f} [{x[x.yr == 2024].u.mean():+.1f}/{x[x.yr >= 2025].u.mean():+.1f}]" for k, x in g.groupby("nw") if len(x) >= 15))
    for k, x in L0.groupby("nw"): pr(f"  N3 усі: {k} {len(x)} ${x.u.mean():+.2f} {100*(x.u > 0).mean():.0f}% [{x[x.yr == 2024].u.mean():+.2f}/{x[x.yr >= 2025].u.mean():+.2f}]")

# ---------- v41: угоди поруч із рішенням ФРС (±24 год) на портфель — записано ДО запуску ----------
pr("\n=== v41 ФРС ±24 год НА ПОРТФЕЛЬ ===")
if len(NW):
    fts = NW[NW.kind == "FOMC"].ts_utc.to_numpy(int)
    near = np.array([bool((np.abs(fts - t) <= 86400).any()) for t in L0.t_in])
    pk = (L0.cr >= 11).to_numpy()
    def mul(m):
        d_ = L0.copy(); k = np.where(m, np.minimum(d_.w * 1.5, 1.5) / d_.w, 1.0); d_["u"] = d_.u * k; return d_
    for nm_, d_ in (("набір 10.12 без пачки", L0), ("+ пачка (як тепер у боті)", mul(pk)), ("+ пачка + ФРС ±24 год ×1,5", mul(pk | near))):
        pr(f"  {nm_}: {eqline(d_)}"); pr("      по роках: " + " ".join(f"{y}:{g.u.sum():+.0f}" for y, g in d_.groupby("yr")))
    x = L0[near].copy(); pr(f"  угод поруч із ФРС: {len(x)} (≈{len(x) / 35:.1f} на місяць), ${x.u.mean():+.2f}, {100*(x.u > 0).mean():.0f}% у плюсі; по роках " + " ".join(f"{y}:{g.u.mean():+.1f}({len(g)})" for y, g in x.groupby("yr")))
    x["fm"] = [int(fts[np.argmin(np.abs(fts - t))] // 86400) for t in x.t_in]
    pr("  по засіданнях (сума $): " + " ".join(f"{pd.Timestamp(d * 86400, unit='s').strftime('%y-%m')}:{g.u.sum():+.0f}" for d, g in x.groupby("fm")))

# ---------- v42 ДЕНЬ BTC/ETH ДЛЯ РАНКОВОГО ОГЛЯДУ (11.12.2026, власниця: «від якого рівня до якого, в якому напрямку — на основі наших метрик») ----------
# Записано ДО запуску. День = 06:00 UTC (08:00 Київ взимку) → 06:00 наступного дня, годинні свічки. Стан на 06:00 — лише з минулого.
# D1 діапазон дня: на скільки ATR(14 днів) ціна піде вгору/вниз від 06:00 (медіана, 70%, 90%). D2 чи торкнеться вчорашнього максимуму / мінімуму,
# 20-денного максимуму / мінімуму. D3 напрям дня (закриття 06:00→06:00) за станом: тренд MA50/MA200, RSI, вчорашній день, де ціна в 20-денному діапазоні,
# зміна за 20 днів, день тижня, наші правила (LATE / BTCHOT / RALLY / ALTRUN). Вибір — 2022–24, перевірка — 2025–26; «стійко» = в обох > 55% або < 45%.
pr("\n=== v42 ДЕНЬ BTC/ETH ===")
def day_table(a):
    t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
    dd = pd.DataFrame({"t": t, "h": h, "l": l, "c": c}); dd["d"] = ((dd.t - 6 * 3600) // 86400).astype(int)
    g = dd.groupby("d").agg(o=("c", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size"))
    g = g[g.n >= 20]
    pc = g.c.shift(1)
    tr = np.maximum(g.h, pc) - np.minimum(g.l, pc); g["atr"] = tr.rolling(14).mean().shift(1)
    g["o"] = pc                                                                                   # вхід = закриття попереднього дня о 06:00
    g["up"] = (g.h - g.o) / g.atr; g["dn"] = (g.o - g.l) / g.atr; g["ret"] = g.c / g.o - 1
    g["ph"], g["pl"] = g.h.shift(1), g.l.shift(1)
    g["h20"], g["l20"] = g.h.shift(1).rolling(20).max(), g.l.shift(1).rolling(20).min()
    ma = lambda n: g.c.shift(1).rolling(n).mean()
    m50, m200 = ma(50), ma(200)
    g["trend"] = np.where((g.o > m50) & (m50 > m200), "тренд угору", np.where((g.o < m50) & (m50 < m200), "тренд униз", "без тренду"))
    d_ = g.c.diff(); ag = d_.clip(lower=0).ewm(alpha=1 / 14).mean(); al = (-d_.clip(upper=0)).ewm(alpha=1 / 14).mean(); rsi = (100 - 100 / (1 + ag / al)).shift(1)
    g["rsi"] = pd.cut(rsi, [0, 30, 45, 55, 70, 100], labels=["RSI<30", "30–45", "45–55", "55–70", "RSI>70"]).astype(str)
    yr_ = (g.c.shift(1) / g.c.shift(2) - 1) / (g.atr / g.o)
    g["yday"] = pd.cut(yr_, [-99, -1, -0.3, 0.3, 1, 99], labels=["учора сильно вниз", "учора вниз", "учора на місці", "учора вгору", "учора сильно вгору"]).astype(str)
    pos = (g.o - g.l20) / (g.h20 - g.l20)
    g["pos"] = pd.cut(pos, [-9, 0.2, 0.8, 9], labels=["біля дна 20 днів", "посередині", "біля стелі 20 днів"]).astype(str)
    c20 = g.c.shift(1) / g.c.shift(21) - 1
    g["c20"] = pd.cut(c20, [-9, -0.15, -0.05, 0.05, 0.15, 9], labels=["20 дн −15%+", "−5…−15%", "±5%", "+5…+15%", "20 дн +15%+"]).astype(str)
    g["dow"] = [("пн", "вт", "ср", "чт", "пт", "сб", "нд")[pd.Timestamp(int(d) * 86400 + 6 * 3600, unit="s").dayofweek] for d in g.index]
    g["yr"] = [pd.Timestamp(int(d) * 86400, unit="s").year for d in g.index]
    return g.dropna(subset=["atr", "ret", "h20"])
for sym in ("BTCUSDT", "ETHUSDT"):
    if sym not in H1: continue
    g = day_table(H1[sym]); g = g[g.yr >= 2022]
    pr(f"\n  {sym}: днів {len(g)}; ATR(14 днів) зараз ≈ {100 * g.atr.iloc[-1] / g.o.iloc[-1]:.1f}% ціни")
    for k_, col in (("вгору від 08:00", "up"), ("вниз від 08:00", "dn")):
        q = g[col].quantile([0.5, 0.7, 0.9])
        pr(f"  D1 {k_}: медіана {q[0.5]:.2f} ATR · у 70% днів не більше {q[0.7]:.2f} ATR · у 90% — {q[0.9]:.2f} ATR [2025–26: медіана {g[g.yr >= 2025][col].median():.2f}]")
    both = ((g.h >= g.o * (1 + 0.5 * g.atr / g.o)) & (g.l <= g.o * (1 - 0.5 * g.atr / g.o))).mean()
    pr(f"  D1 обидва боки по 0,5 ATR за день: {100 * both:.0f}% днів")
    for nm_, lv, sgn in (("учорашній максимум", "ph", 1), ("учорашній мінімум", "pl", -1), ("20-денний максимум", "h20", 1), ("20-денний мінімум", "l20", -1)):
        x = g[(g[lv] - g.o) * sgn > 0]
        hit = (x.h >= x[lv]) if sgn > 0 else (x.l <= x[lv])
        dist = ((x[lv] - x.o) * sgn / x.atr)
        pr(f"  D2 {nm_}: торкнеться за день у {100 * hit.mean():.0f}% (до 0,5 ATR: {100 * hit[dist <= 0.5].mean():.0f}%, 0,5–1 ATR: {100 * hit[(dist > 0.5) & (dist <= 1)].mean():.0f}%, далі 1 ATR: {100 * hit[dist > 1].mean():.0f}%)")
    base_up = (g.ret > 0).mean()
    pr(f"  D3 усі дні: угору {100 * base_up:.0f}% [{100 * (g[g.yr <= 2024].ret > 0).mean():.0f} | {100 * (g[g.yr >= 2025].ret > 0).mean():.0f}]")
    for col in ("trend", "rsi", "yday", "pos", "c20", "dow"):
        rows_ = []
        for k_, x in g.groupby(col):
            if len(x) < 30 or k_ == "nan": continue
            a1, a2 = (x[x.yr <= 2024].ret > 0).mean(), (x[x.yr >= 2025].ret > 0).mean()
            st = " ✅стійко вгору" if a1 > 0.55 and a2 > 0.55 else (" ✅стійко вниз" if a1 < 0.45 and a2 < 0.45 else "")
            rows_.append(f"{k_} {len(x)}: {100 * (x.ret > 0).mean():.0f}% [{100 * a1:.0f}|{100 * a2:.0f}] сер {100 * x.ret.mean():+.2f}%{st}")
        pr(f"  D3 {col}: " + " · ".join(rows_))
    for col in ("trend", "yday", "pos"):                                                         # діапазон дня за станом: куди далі ходить
        pr(f"  D4 {col}: " + " · ".join(f"{k_}: вгору {x.up.median():.2f} / вниз {x.dn.median():.2f} ATR" for k_, x in g.groupby(col) if len(x) >= 30 and k_ != "nan"))

# ---------- v43 ПУНКТИ ДУЕТУ НА ПОРТФЕЛЬ $4000 (11.12.2026, прохання власниці) — записано ДО запуску ----------
# База = як тепер у боті (набір 10.12 + пачка 11+). Варіанти:
#  P1 «другий суддя» СВІНГу: модель (HistGradientBoosting) оцінює шанс виграшу угоди СВІНГ з її ознак; на кожен рік вчиться лише на попередніх роках
#     (2024 ← 2022–23, 2025 ← 2022–24, 2026 ← 2022–25); нижні 30% (поріг з навчальних років) — не надсилати, верхні 30% — ризик ×1,5 (до $15).
#  P3 ⭐ TOP ІНТРАДЕЙ (BTC за добу і за 4 год за нас, монета не пройшла +2,1…4%) → ризик ×1,5 (до $15).
#  P6 не більше 20 відкритих угод в один бік (21-у не відкриваємо, поки не закриється одна).
#  P2 докупівля СВІНГу, коли натовп сильно проти (з trade_crowd_lab, data/crowd_add.csv.gz) — якщо файл є.
pr("\n=== v43 ПУНКТИ ДУЕТУ НА $4000 ===")
B0 = L0.copy(); B0["u"] = np.where(B0.cr >= 11, B0.u * np.minimum(B0.w * 1.5, 1.5) / B0.w, B0.u); B0["w2"] = np.where(B0.cr >= 11, np.minimum(B0.w * 1.5, 1.5), B0.w)
def scale(d_, m, f):
    d_ = d_.copy(); nw = np.where(m, np.minimum(d_.w2 * f, 1.5), d_.w2); d_["u"] = d_.u * nw / d_.w2; d_["w2"] = nw; return d_
def show(nm_, d_):
    pr(f"  {nm_}: {eqline(d_)}"); pr("      по роках: " + " ".join(f"{y}:{g.u.sum():+.0f}" for y, g in d_.groupby("yr")) + f" · у плюсі {100*(d_.u > 0).mean():.0f}% угод")
show("0 як тепер у боті", B0)
# P1
try:
    from sklearn.ensemble import HistGradientBoostingClassifier
    J = pd.read_csv(sys.argv[1]); J["t_in"] = J.ts + 14400; J["win"] = (J.usd > 0).astype(int); J["sigc"] = J.sig.map({"donchian": 0, "rsi2": 1, "boll": 2}).fillna(3)
    FX = ["side", "sigc", "ret6", "ret18", "ret42", "ret180", "atr_pct", "dist200", "rsi", "volx", "rpos", "btc7", "btcd", "hour", "dow", "risk_pct"]
    J["p"] = np.nan; J["lo"] = np.nan; J["hi"] = np.nan
    for Y in (2024, 2025, 2026):
        tr_ = J[J.y < Y]; te = J.y == Y
        mdl = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_depth=4, random_state=1).fit(tr_[FX], tr_.win)
        ptr = mdl.predict_proba(tr_[FX])[:, 1]; J.loc[te, "p"] = mdl.predict_proba(J.loc[te, FX])[:, 1]
        J.loc[te, "lo"], J.loc[te, "hi"] = np.quantile(ptr, 0.3), np.quantile(ptr, 0.7)
    J["jd"] = np.where(J.p < J.lo, "слабка", np.where(J.p > J.hi, "сильна", "звичайна"))
    key = {(s, int(sd), int(t)): j for s, sd, t, j in zip(J.sym, J.side, J.t_in, J.jd)}
    B0["jd"] = [key.get((s, int(sd), int(t)), "—") if src == "СВІНГ" else "—" for s, sd, t, src in zip(B0.sym, B0.side, B0.t_in, B0.src)]
    for k_, g in B0[B0.jd != "—"].groupby("jd"): pr(f"  P1 суддя: {k_} {len(g)} угод ${g.u.mean():+.2f} {100*(g.u > 0).mean():.0f}% у плюсі · по роках " + " ".join(f"{y}:{x.u.mean():+.1f}" for y, x in g.groupby("yr")))
    pr(f"  P1 СВІНГ угод у базі: {(B0.src == 'СВІНГ').sum()}, знайдено оцінку суддi: {(B0.jd != '—').sum()}")
    P1 = scale(B0[B0.jd != "слабка"], (B0[B0.jd != "слабка"].jd == "сильна").to_numpy(), 1.5); show("P1 «другий суддя» (слабкі не брати, сильні ×1,5)", P1)
    show("P1a лише «слабкі не брати»", B0[B0.jd != "слабка"]); show("P1b лише «сильні ×1,5»", scale(B0, (B0.jd == "сильна").to_numpy(), 1.5))
except Exception as exc:
    pr(f"  P1: помилка {type(exc).__name__}: {exc}"); P1 = None
# P3
tk = {(s, int(t)) for s, t, b24, b4, r24 in zip(SENT.sym, SENT.ts, SENT.b24s, SENT.b4s, SENT.r24) if b24 > 0 and b4 > 0 and not (2.1 < r24 <= 4.0)}
mT = np.array([src == "ІНТРАДЕЙ" and (s, int(t)) in tk for s, t, src in zip(B0.sym, B0.t_in, B0.src)])
g = B0[mT]; pr(f"  P3 ⭐ TOP ІНТРАДЕЙ у базі: {len(g)} угод ${g.u.mean():+.2f} {100*(g.u > 0).mean():.0f}% · решта ІНТРАДЕЮ ${B0[(B0.src == 'ІНТРАДЕЙ') & ~mT].u.mean():+.2f} · по роках " + " ".join(f"{y}:{x.u.mean():+.1f}" for y, x in g.groupby("yr")))
P3 = scale(B0, mT, 1.5); show("P3 ⭐ TOP ІНТРАДЕЙ → $15", P3)
# P6
def cap20(d_, N=20):
    d_ = d_.sort_values("t_in"); keep = []; opn = {1: [], -1: []}
    for r in d_.itertuples():
        o = [x for x in opn[r.side] if x > r.t_in]; opn[r.side] = o
        if len(o) >= N: keep.append(False); continue
        keep.append(True); opn[r.side].append(r.t_out)
    return d_[np.array(keep)]
P6 = cap20(B0); show(f"P6 не більше 20 відкритих в один бік (відсіяно {len(B0) - len(P6)})", P6)
show("P6 з лімітом 30", cap20(B0, 30))
# P2
CP = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "data", "crowd_add.csv.gz")
if os.path.exists(CP):
    CA = pd.read_csv(CP); sw = B0[B0.src == "СВІНГ"]; keys = {(s, int(sd)): [] for s, sd in zip(sw.sym, sw.side)}
    for s, sd, t in zip(sw.sym, sw.side, sw.t_in): keys[(s, int(sd))].append(int(t))
    ok = [any(abs(t0 + 14400 - x) <= 3600 for x in keys.get((s, int(sd)), [])) for s, sd, t0 in zip(CA.sym, CA.side, CA.ts)]   # ts у crowd_add = відкриття бару сигналу, t_in = його закриття
    AD = CA[np.array(ok)].copy(); AD = pd.DataFrame({"src": "ДОКУПІВЛЯ", "sym": AD.sym, "side": AD.side, "t_in": AD.t_add, "t_out": AD.t_out, "u": AD.u, "yr": pd.to_datetime(AD.t_add, unit="s").dt.year, "w2": 1.0})
    pr(f"  P2 докупівель до надісланих СВІНГів: {len(AD)} (із {len(CA)}), ${AD.u.mean():+.2f} на докупівлю, {100*(AD.u > 0).mean():.0f}% у плюсі · по роках " + " ".join(f"{y}:{x.u.mean():+.1f}({len(x)})" for y, x in AD.groupby("yr")))
    show("P2 + докупівля, коли натовп сильно проти", pd.concat([B0[cols + ["w2"]], AD[cols + ["w2"]]]))
    show("P2 + P3", pd.concat([P3[cols + ["w2"]], AD[cols + ["w2"]]]))
else:
    pr("  P2: файлу докупівель ще немає (trade_crowd_lab не запускався)")

# ---------- v44 СЕСІЇ: свіп максимуму/мінімуму попередньої сесії і що далі (11.12.2026, власниця) — записано ДО запуску ----------
# ГІПОТЕЗА / ЗОВНІШНЄ (ICT-сесії). Годинні свічки, UTC без літнього часу: АЗІЯ 00–07, ЛОНДОН 07–12, НЬЮ-ЙОРК 13–20.
# Сценарії: A «Лондон зняв максимум Азії і о 12:00 закрився назад нижче нього» (маніпуляція вгору → ідея SHORT), дзеркально для мінімуму;
#           B «Лондон зняв максимум Азії і втримався вище» (пробій); C «Лондон не зняв жодного боку»; D «Нью-Йорк зняв максимум/мінімум Лондона і о 16:00 повернувся».
# Для A/D: вхід на закритті (12:00 / 16:00), стоп = за екстремумом свіпу + 0,1%; цілі: середина діапазону попередньої сесії, протилежний край, 1R, 2R.
# Імовірність «дійшла до цілі раніше за стоп» до 24:00 UTC; частка, коли стоп вибиває; $ на угоду при ризику $10 і цілі «протилежний край».
# Окремо BTC, ETH і альти разом; [2022–24 | 2025–26]. Для B/C — куди ходить ціна до кінця дня (у діапазонах Азії).
pr("\n=== v44 СЕСІЇ ===")
def sess_rows(a):
    t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; hr = ((t // 3600) % 24).astype(int); dd = (t // 86400).astype(int); out = []
    idx = pd.Series(np.arange(len(t))).groupby(dd).agg(list)
    for d, ii in idx.items():
        if len(ii) != 24: continue
        ii = np.array(ii); H, L, C = h[ii], l[ii], c[ii]
        AH, AL = H[0:7].max(), L[0:7].min(); LH, LL = H[7:12].max(), L[7:12].min(); c12 = C[11]; c16 = C[15]
        if AH <= AL: continue
        yr = pd.Timestamp(int(d) * 86400, unit="s").year
        def run(k0, sd, e, sl, tgts):
            res = {}; risk = abs(e - sl)
            if risk <= 0 or risk / e > 0.05: return None
            for nm, tp in tgts.items():
                if sd * (tp - e) <= 0: res[nm] = "вже"; continue
                r_ = "нічого"
                for k in range(k0, 24):
                    if (H[k] >= sl) if sd < 0 else (L[k] <= sl): r_ = "стоп"; break
                    if (L[k] <= tp) if sd < 0 else (H[k] >= tp): r_ = "ціль"; break
                res[nm] = r_
            tp = tgts["протилежний край"]; u = None
            if sd * (tp - e) > 0:
                R = None
                for k in range(k0, 24):
                    if (H[k] >= sl) if sd < 0 else (L[k] <= sl): R = -1.0; how = "sl"; break
                    if (L[k] <= tp) if sd < 0 else (H[k] >= tp): R = sd * (tp - e) / risk; how = "tp"; break
                if R is None: R = sd * (C[23] - e) / risk; how = "time"
                u = 10 * (R - cost(how, risk / e))
            return res, u, risk / e
        m = (AH + AL) / 2
        if LH > AH and c12 < AH and not LL < AL:
            x = run(12, -1, c12, LH * 1.001, {"середина Азії": m, "протилежний край": AL, "1R": c12 - (LH * 1.001 - c12), "2R": c12 - 2 * (LH * 1.001 - c12)})
            if x: out.append(dict(yr=yr, sc="A Лондон зняв МАКСИМУМ Азії і повернувся → SHORT", res=x[0], u=x[1], rp=x[2]))
        if LL < AL and c12 > AL and not LH > AH:
            x = run(12, 1, c12, LL * 0.999, {"середина Азії": m, "протилежний край": AH, "1R": c12 + (c12 - LL * 0.999), "2R": c12 + 2 * (c12 - LL * 0.999)})
            if x: out.append(dict(yr=yr, sc="A Лондон зняв МІНІМУМ Азії і повернувся → LONG", res=x[0], u=x[1], rp=x[2]))
        if LH > AH and c12 > AH: out.append(dict(yr=yr, sc="B Лондон пробив максимум Азії і втримався", up=(H[12:].max() - c12) / (AH - AL), dn=(c12 - L[12:].min()) / (AH - AL), back=bool(L[12:].min() < AH), cont=bool(H[12:].max() > LH)))
        if LL < AL and c12 < AL: out.append(dict(yr=yr, sc="B Лондон пробив мінімум Азії і втримався", up=(H[12:].max() - c12) / (AH - AL), dn=(c12 - L[12:].min()) / (AH - AL), back=bool(H[12:].max() > AL), cont=bool(L[12:].min() < LL)))
        if LH <= AH and LL >= AL: out.append(dict(yr=yr, sc="C Лондон усередині Азії", hitH=bool(H[12:].max() > AH), hitL=bool(L[12:].min() < AL)))
        NH, NL = H[13:16].max(), L[13:16].min(); m2 = (LH + LL) / 2
        if NH > LH and c16 < LH and LH > LL:
            x = run(16, -1, c16, NH * 1.001, {"середина Азії": m2, "протилежний край": LL, "1R": c16 - (NH * 1.001 - c16), "2R": c16 - 2 * (NH * 1.001 - c16)})
            if x: out.append(dict(yr=yr, sc="D Нью-Йорк зняв МАКСИМУМ Лондона і повернувся → SHORT", res=x[0], u=x[1], rp=x[2]))
        if NL < LL and c16 > LL and LH > LL:
            x = run(16, 1, c16, NL * 0.999, {"середина Азії": m2, "протилежний край": LH, "1R": c16 + (c16 - NL * 0.999), "2R": c16 + 2 * (c16 - NL * 0.999)})
            if x: out.append(dict(yr=yr, sc="D Нью-Йорк зняв МІНІМУМ Лондона і повернувся → LONG", res=x[0], u=x[1], rp=x[2]))
    return out
SS = []
for s, a in H1.items():
    grp = "BTC" if s == "BTCUSDT" else ("ETH" if s == "ETHUSDT" else "альти")
    for r in sess_rows(a): r["grp"] = grp; SS.append(r)
SS = pd.DataFrame(SS); SS = SS[SS.yr >= 2022]
for (grp, sc), g in SS.groupby(["grp", "sc"]):
    E_, L_ = g[g.yr <= 2024], g[g.yr >= 2025]; nd = len(g)
    if sc.startswith(("A", "D")):
        def pr_(x, nm): v = [r[nm] for r in x.res]; n = sum(1 for q in v if q != "вже"); return (100 * sum(1 for q in v if q == "ціль") / n) if n else float("nan")
        def ps_(x): v = [r["протилежний край"] for r in x.res]; return 100 * sum(1 for q in v if q == "стоп") / max(1, len(v))
        tg = " · ".join(f"{nm}: {pr_(g, nm):.0f}% [{pr_(E_, nm):.0f}|{pr_(L_, nm):.0f}]" for nm in ("середина Азії", "протилежний край", "1R", "2R"))
        uu = g.u.dropna()
        pr(f"  {grp} · {sc}: {nd} днів ({nd / max(1, g.yr.nunique()) :.0f}/рік) · стоп {100 * g.rp.median():.2f}% · до цілі раніше за стоп — {tg} · стоп вибиває до кінця дня {ps_(g):.0f}% · угода до протилежного краю ${uu.mean():+.2f} [{E_.u.dropna().mean():+.2f}|{L_.u.dropna().mean():+.2f}]")
    elif sc.startswith("B"):
        pr(f"  {grp} · {sc}: {nd} днів · повернувся назад у діапазон Азії {100 * g.back.mean():.0f}% [{100 * E_.back.mean():.0f}|{100 * L_.back.mean():.0f}] · пішов далі за максимум/мінімум Лондона {100 * g.cont.mean():.0f}% [{100 * E_.cont.mean():.0f}|{100 * L_.cont.mean():.0f}] · медіана ходу вгору {g.up.median():.2f} / вниз {g.dn.median():.2f} діапазону Азії")
    else:
        pr(f"  {grp} · {sc}: {nd} днів · потім зняли максимум Азії {100 * g.hitH.mean():.0f}% [{100 * E_.hitH.mean():.0f}|{100 * L_.hitH.mean():.0f}] · мінімум {100 * g.hitL.mean():.0f}% [{100 * E_.hitL.mean():.0f}|{100 * L_.hitL.mean():.0f}]")

# ---------- v45 СЕСІЇ: де ставити стоп і тейк, щоб сценарій після свіпу був у плюсі (11.12.2026, власниця) — записано ДО запуску ----------
# Сценарії A (Лондон зняв край Азії і о 12:00 UTC повернувся) і D (Нью-Йорк зняв край Лондона і о 16:00 повернувся); вхід на закритті години повернення.
# Сітка: стоп за точкою свіпу на 0,1% / 0,25 / 0,5 / 1,0 діапазону попередньої сесії; тейк: середина діапазону, протилежний край, 1R, 1,5R, 2R;
# тримати до 24:00 UTC або 24 год. Ризик $10, комісія як завжди. Вибір: найкращий $ на угоду у 2022–24 (n ≥ 100) окремо для кожної групи і сценарію;
# перевірка — той самий варіант у 2025–26. «Робочий» = плюс в обох періодах. Плюс імовірності: тейк раніше за стоп, стоп, ні те ні те.
pr("\n=== v45 СЕСІЇ: СТОП І ТЕЙК ===")
def sess_grid(a):
    t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; dd = (t // 86400).astype(int); out = []
    idx = pd.Series(np.arange(len(t))).groupby(dd).agg(list)
    keys = list(idx.index); pos = {d: i for i, d in enumerate(keys)}
    for d, ii in idx.items():
        if len(ii) != 24: continue
        ii = np.array(ii); nxt = idx.get(d + 1); jj = np.r_[ii, np.array(nxt)] if nxt is not None and len(nxt) == 24 else ii
        H, L, C = h[jj], l[jj], c[jj]; yr = pd.Timestamp(int(d) * 86400, unit="s").year
        AH, AL = H[0:7].max(), L[0:7].min(); LH, LL = H[7:12].max(), L[7:12].min()
        cases = []
        if AH > AL:
            if LH > AH and C[11] < AH and not LL < AL: cases.append(("A", -1, 12, C[11], LH, AH, AL))
            if LL < AL and C[11] > AL and not LH > AH: cases.append(("A", 1, 12, C[11], LL, AH, AL))
        NH, NL = H[13:16].max(), L[13:16].min()
        if LH > LL:
            if NH > LH and C[15] < LH: cases.append(("D", -1, 16, C[15], NH, LH, LL))
            if NL < LL and C[15] > LL: cases.append(("D", 1, 16, C[15], NL, LH, LL))
        for sc, sd, k0, e, ext, top, bot in cases:
            rng = top - bot; mid = (top + bot) / 2
            for sk, pad in (("0,1%", 0.001 * e), ("0,25 діап.", 0.25 * rng), ("0,5 діап.", 0.5 * rng), ("1 діап.", 1.0 * rng)):
                sl = ext - sd * pad; R = sd * (e - sl)
                if R <= 0 or R / e > 0.08: continue
                for tk, tp in (("середина", mid), ("протилежний край", bot if sd < 0 else top), ("1R", e + sd * R), ("1,5R", e + sd * 1.5 * R), ("2R", e + sd * 2 * R)):
                    if sd * (tp - e) <= 0: continue
                    for hk, end in (("до кінця дня", 24), ("24 год", min(len(C), k0 + 24))):
                        res = "час"; x = None
                        for k in range(k0, end):
                            if (L[k] <= sl) if sd > 0 else (H[k] >= sl): res = "стоп"; x = -1.0; how = "sl"; break
                            if (H[k] >= tp) if sd > 0 else (L[k] <= tp): res = "тейк"; x = sd * (tp - e) / R; how = "tp"; break
                        if x is None: x = sd * (C[end - 1] - e) / R; how = "time"
                        out.append((sc, sd, sk, tk, hk, yr, res, 10 * (x - cost(how, R / e))))
    return out
G2 = []
for s, a in H1.items():
    grp = "BTC" if s == "BTCUSDT" else ("ETH" if s == "ETHUSDT" else "альти")
    G2 += [(grp,) + r for r in sess_grid(a)]
G2 = pd.DataFrame(G2, columns=["grp", "sc", "sd", "sk", "tk", "hk", "yr", "res", "u"]); G2 = G2[G2.yr >= 2022]
for (grp, sc, sd), g in G2.groupby(["grp", "sc", "sd"]):
    tr_ = g[g.yr <= 2024].groupby(["sk", "tk", "hk"]).u.agg(["mean", "size"]); tr_ = tr_[tr_["size"] >= 100].sort_values("mean", ascending=False)
    nm = f"{grp} · {'A Лондон зняв край Азії' if sc == 'A' else 'D Нью-Йорк зняв край Лондона'} → {'LONG' if sd > 0 else 'SHORT'}"
    for rank, ((sk, tk, hk), row) in enumerate(tr_.head(2).iterrows()):
        x = g[(g.sk == sk) & (g.tk == tk) & (g.hk == hk)]; te = x[x.yr >= 2025]
        pt = lambda y, r_: 100 * (y.res == r_).mean()
        ok = "✅ РОБОЧИЙ" if row["mean"] > 0 and te.u.mean() > 0 else "❌"
        pr(f"  {nm} · #{rank + 1} стоп {sk} · тейк {tk} · {hk}: 2022–24 ${row['mean']:+.2f} ({int(row['size'])}) → 2025–26 ${te.u.mean():+.2f} ({len(te)}) {ok} · тейк {pt(x, 'тейк'):.0f}% / стоп {pt(x, 'стоп'):.0f}% / за часом {pt(x, 'час'):.0f}%")

# ---------- v46 СЕСІЇ + КОНТЕКСТ СТАРШОГО ТАЙМФРЕЙМУ (11.12.2026, власниця: «від старшого таймфрейму, рівні попередніх днів, новини») — записано ДО запуску ----------
# Ті самі сценарії A/D. Налаштування (фіксовані, ДО запуску): стоп за точкою свіпу на 0,25 або 0,5 діапазону попередньої сесії; тейк — середина, протилежний край або 1,5R; до 24 год.
# Умови (лише з минулого): K1 денний тренд BTC монети (MA50/MA200) і чи свіп У БІК тренду; K2 свіп заодно зняв максимум/мінімум попереднього дня; K3 свіп зняв 20-денний максимум/мінімум;
# K4 ціна в 20-денному діапазоні (дно/середина/стеля); K5 учорашній день (сильний рух > 1 ATR / звичайний); K6 рішення ФРС ±24 год; K7 день тижня.
# Вибір: умова + налаштування з $ > 0 у 2022–24 (n ≥ 60) → перевірка 2025–26. Показуємо лише «в плюсі в обох періодах», відсортовано за 2025–26.
pr("\n=== v46 СЕСІЇ + КОНТЕКСТ ===")
fomc_ts = NW[NW.kind == "FOMC"].ts_utc.to_numpy(int) if len(NW) else np.array([], int)
def sess_ctx(a):
    t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]; dd = (t // 86400).astype(int); out = []
    idx = pd.Series(np.arange(len(t))).groupby(dd).agg(list)
    D = pd.DataFrame({"d": dd, "h": h, "l": l, "c": c}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    m50, m200 = D.c.rolling(50).mean().shift(1), D.c.rolling(200).mean().shift(1); pc = D.c.shift(1)
    tr = (np.maximum(D.h, D.c.shift(1)) - np.minimum(D.l, D.c.shift(1))).rolling(14).mean().shift(1)
    pdh, pdl = D.h.shift(1), D.l.shift(1); h20, l20 = D.h.shift(1).rolling(20).max(), D.l.shift(1).rolling(20).min()
    ymv = (D.c.shift(1) - D.c.shift(2)) / tr
    for d, ii in idx.items():
        if len(ii) != 24 or d not in D.index or not np.isfinite(m200.get(d, np.nan)): continue
        nxt = idx.get(d + 1); jj = np.r_[ii, np.array(nxt)] if nxt is not None and len(nxt) == 24 else np.array(ii)
        H, L, C = h[jj], l[jj], c[jj]; yr = pd.Timestamp(int(d) * 86400, unit="s").year
        AH, AL = H[0:7].max(), L[0:7].min(); LH, LL = H[7:12].max(), L[7:12].min(); NH, NL = H[13:16].max(), L[13:16].min()
        p0 = pc[d]; trend = 1 if (p0 > m50[d] > m200[d]) else (-1 if (p0 < m50[d] < m200[d]) else 0)
        pos = (p0 - l20[d]) / (h20[d] - l20[d]) if h20[d] > l20[d] else np.nan
        ctx = {"K1": ("тренд угору" if trend > 0 else ("тренд униз" if trend < 0 else "без тренду")), "K4": ("біля дна 20 дн" if pos < 0.2 else ("біля стелі 20 дн" if pos > 0.8 else "посередині 20 дн")),
               "K5": ("учора сильний рух" if abs(ymv[d]) > 1 else "учора звичайно"), "K6": ("ФРС ±24 год" if len(fomc_ts) and (np.abs(fomc_ts - (d * 86400 + 43200)) <= 86400).any() else "без ФРС"),
               "K7": ("пн", "вт", "ср", "чт", "пт", "сб", "нд")[pd.Timestamp(int(d) * 86400, unit="s").dayofweek]}
        cases = []
        if AH > AL:
            if LH > AH and C[11] < AH and not LL < AL: cases.append(("A", -1, 12, C[11], LH, AH, AL))
            if LL < AL and C[11] > AL and not LH > AH: cases.append(("A", 1, 12, C[11], LL, AH, AL))
        if LH > LL:
            if NH > LH and C[15] < LH: cases.append(("D", -1, 16, C[15], NH, LH, LL))
            if NL < LL and C[15] > LL: cases.append(("D", 1, 16, C[15], NL, LH, LL))
        for sc, sd, k0, e, ext, top, bot in cases:
            cx = dict(ctx); cx["K1s"] = "свіп У БІК тренду" if trend == sd else ("свіп ПРОТИ тренду" if trend == -sd else "без тренду")
            cx["K2"] = "зняв і рівень попер. дня" if ((ext < pdl[d]) if sd > 0 else (ext > pdh[d])) else "рівень дня не знято"
            cx["K3"] = "зняв і 20-денний край" if ((ext < l20[d]) if sd > 0 else (ext > h20[d])) else "20-денний край не знято"
            rng = top - bot; mid = (top + bot) / 2
            for sk, pad in (("0,25", 0.25 * rng), ("0,5", 0.5 * rng)):
                sl = ext - sd * pad; R = sd * (e - sl)
                if R <= 0 or R / e > 0.08: continue
                for tk, tp in (("середина", mid), ("протилежний край", bot if sd < 0 else top), ("1,5R", e + sd * 1.5 * R)):
                    if sd * (tp - e) <= 0: continue
                    end = min(len(C), k0 + 24); x = None; res = "час"
                    for k in range(k0, end):
                        if (L[k] <= sl) if sd > 0 else (H[k] >= sl): x = -1.0; how = "sl"; res = "стоп"; break
                        if (H[k] >= tp) if sd > 0 else (L[k] <= tp): x = sd * (tp - e) / R; how = "tp"; res = "тейк"; break
                    if x is None: x = sd * (C[end - 1] - e) / R; how = "time"
                    out.append(dict(sc=sc, sd=sd, sk=sk, tk=tk, yr=yr, res=res, u=10 * (x - cost(how, R / e)), **cx))
    return out
G3 = []
for s, a in H1.items():
    grp = "BTC" if s == "BTCUSDT" else ("ETH" if s == "ETHUSDT" else "альти")
    for r in sess_ctx(a): r["grp"] = grp; G3.append(r)
G3 = pd.DataFrame(G3); G3 = G3[G3.yr >= 2022]; found = []
for (grp, sc, sd, sk, tk), g in G3.groupby(["grp", "sc", "sd", "sk", "tk"]):
    for K in ("K1", "K1s", "K2", "K3", "K4", "K5", "K6", "K7"):
        for v, x in g.groupby(K):
            E_, L_ = x[x.yr <= 2024], x[x.yr >= 2025]
            if len(E_) < 60 or len(L_) < 25: continue
            if E_.u.mean() > 0 and L_.u.mean() > 0:
                found.append((L_.u.mean(), f"{grp} · {'A Лондон зняв край Азії' if sc == 'A' else 'D Нью-Йорк зняв край Лондона'} → {'LONG' if sd > 0 else 'SHORT'} · стоп +{sk} діап. · тейк {tk} · умова «{v}»: "
                                           f"2022–24 ${E_.u.mean():+.2f} ({len(E_)}) | 2025–26 ${L_.u.mean():+.2f} ({len(L_)}) · тейк {100 * (x.res == 'тейк').mean():.0f}% стоп {100 * (x.res == 'стоп').mean():.0f}%"))
pr(f"  комбінацій перевірено: {G3.groupby(['grp', 'sc', 'sd', 'sk', 'tk']).ngroups * 8} (група × сценарій × налаштування × умова); у плюсі в ОБОХ періодах: {len(found)}")
for _, s_ in sorted(found, reverse=True)[:40]: pr("  ✅ " + s_)

# ---------- v47 СКІЛЬКИ ТРИВАЄ ТИША ПІСЛЯ ОБВАЛУ (13.12.2026, власниця) — записано ДО запуску ----------
# Набір як тепер у боті (B0: набір 10.12 + пачка), 2024–26. Обвал = BTC за 20 днів ≤ −15%; початок епізоду — перший такий день після 30+ днів без нього.
# «Норма» = медіана сигналів за 7 днів (ковзна) за весь період. Рахуємо: сигналів на день у 1-й і 2-й тиждень після початку, і через скільки днів
# ковзне 7-денне середнє знову ≥ 70% норми; $ угод, відкритих у тиші (до повернення), і за 30 днів після повернення.
pr("\n=== v47 ТИША ПІСЛЯ ОБВАЛУ ===")
dB2 = BDD.c; c20s = dB2 / dB2.shift(20) - 1
day_n = B0.groupby((B0.t_in // 86400).astype(int)).size()
d0_, d1_ = int(B0.t_in.min() // 86400), int(B0.t_in.max() // 86400)
dn = day_n.reindex(range(d0_, d1_ + 1), fill_value=0); r7 = dn.rolling(7, min_periods=7).mean(); norm = r7.median()
pr(f"  норма: {norm:.1f} сигналів на день (медіана 7-денного середнього); у середньому {dn.mean():.1f}")
crash_days = [d for d in range(d0_, d1_ + 1) if c20s.get(d, 0) <= -0.15]; starts = []
for d in crash_days:
    if not starts or d - starts[-1][1] > 30: starts.append([d, d])
    else: starts[-1][1] = d
for s0, s1 in starts:
    back = next((d for d in range(s0 + 7, d1_ + 1) if r7.get(d, 0) >= 0.7 * norm), None)
    w1 = dn.loc[s0:s0 + 6].mean(); w2 = dn.loc[s0 + 7:s0 + 13].mean()
    qt = B0[(B0.t_in >= s0 * 86400) & (B0.t_in < (back or s0 + 60) * 86400)]; af = B0[(B0.t_in >= (back or 0) * 86400) & (B0.t_in < ((back or 0) + 30) * 86400)] if back else B0.iloc[:0]
    dd_ = pd.Timestamp(s0 * 86400, unit="s").strftime("%d.%m.%Y")
    pr(f"  обвал з {dd_} (BTC −{-100 * c20s.get(s0, 0):.0f}% за 20 днів; падіння тривало {s1 - s0 + 1} дн.): 1-й тиждень {w1:.1f}/день, 2-й {w2:.1f}/день · "
       f"потік повернувся через {('%d днів' % (back - s0)) if back else 'не повернувся в межах даних'} · у тиші {len(qt)} угод ${qt.u.sum():+.0f} · 30 днів після повернення {len(af)} угод ${af.u.sum():+.0f}")

# ---------- v50 ТИЖНЕВА КАРТА МОНЕТ (TSM) РАЗОМ З НАШИМ НАБОРОМ (13.12.2026, власниця: «шукай інші варіанти угод») — записано ДО запуску ----------
# Ідея — ЗОВНІШНЄ (часовий імпульс, журнал X/Y; тихий запис з 23.11, наживо 2 тижні +$30, +$697). Правило як у тихому записі: щопонеділка 00:00 UTC
# кожна монета за знаком власної зміни за 30 днів (LONG якщо росла, SHORT якщо впала), ваги ∝ 1/мінливість 30 днів, тримати 7 днів, без стопів.
# Тут: монети лабораторії (СВІНГ-монети + BTC), капітал $4 000, «валова позиція» G = частка рахунку (0,25 / 0,5 / 1). Витрати 0,15% від обороту
# (комісія + проковзування). Фандинг НЕ враховано (ГІПОТЕЗА; ≈ ±0,03%/добу від позиції). Простий для рук варіант: лише N найсильніших (|зміна 30 дн|/мінливість),
# N = 5 / 10. Режим: лише коли BTC за 20 днів ≤ −10% (коли наш набір мовчить). Вибір на 2022–24, перевірка 2025–26. Рахуємо $ на рахунок $4 000:
# прибуток, найгірше падіння, найгірший місяць, по роках — окремо і разом з набором B0 (як у боті зараз).
pr("\n=== v50 ТИЖНЕВА КАРТА МОНЕТ ===")
try:
    DC = pd.DataFrame({s: pd.Series(a_[:, 3], index=(a_[:, 0] // 86400).astype(int)).groupby(level=0).last() for s, a_ in H1.items()}).sort_index()
    DC = DC[DC.index >= int(pd.Timestamp("2022-01-01").timestamp() // 86400)]
    RT = DC.pct_change(fill_method=None); VO = RT.rolling(30, min_periods=20).std(); M30 = DC / DC.shift(30) - 1
    bc20 = (BDD.c / BDD.c.shift(20) - 1)
    def tsm(G, N=None, regime=None, side=None):
        pnl = pd.Series(0.0, index=DC.index); w_old = pd.Series(0.0, index=DC.columns); npos = []
        days = [d for d in DC.index if (d + 3) % 7 == 0]                     # 1970-01-01 четвер → (d+3)%7==0 — понеділок
        for k, d in enumerate(days):
            sig = np.sign(M30.loc[d - 1]) if d - 1 in M30.index else None
            vol = VO.loc[d - 1] if d - 1 in VO.index else None
            w = pd.Series(0.0, index=DC.columns)
            ok = sig is not None and (regime is None or bc20.get(d - 1, 0) <= regime)
            if ok:
                sc = (M30.loc[d - 1].abs() / vol).replace([np.inf, -np.inf], np.nan)
                m = sig.notna() & vol.notna() & (vol > 0) & sc.notna() & (sig != 0)
                if side is not None: m &= (sig == side)
                cand = sc[m]
                if N: cand = cand.sort_values(ascending=False).iloc[:N]
                if len(cand):
                    raw = sig[cand.index] / vol[cand.index]; w[cand.index] = raw / raw.abs().sum() * G
            npos.append(int((w != 0).sum()))
            cost_ = (w - w_old).abs().sum() * 4000 * 0.0015; w_old = w
            d_end = days[k + 1] if k + 1 < len(days) else DC.index[-1] + 1
            for t in range(d, d_end):
                if t in RT.index:
                    r = RT.loc[t].fillna(0.0); pnl[t] += float((w * r).sum()) * 4000
            if d in pnl.index: pnl[d] -= cost_
            # ваги «пливуть» за ціною — спрощено: тримаємо постійні ваги тиждень (ГІПОТЕЗА)
        return pnl, (np.mean([x for x in npos if x]) if any(npos) else 0)
    def dstat(p, lo=None, hi=None):
        p = p.copy()
        if lo is not None: p = p[p.index >= lo]
        if hi is not None: p = p[p.index <= hi]
        eq = 4000 + p.cumsum(); pk = np.maximum.accumulate(np.r_[4000, eq.to_numpy()])[1:]; dd = (eq.to_numpy() - pk).min()
        mo = p.groupby(pd.to_datetime(p.index * 86400, unit="s").to_period("M")).sum()
        yr = p.groupby(pd.to_datetime(p.index * 86400, unit="s").year).sum()
        return f"${p.sum():+,.0f} · падіння ${dd:,.0f} · найгірший місяць ${mo.min():+,.0f} · мінусових місяців {100 * (mo < 0).mean():.0f}% · " + " ".join(f"{y}:{v:+,.0f}" for y, v in yr.items())
    bset = B0.groupby((B0.t_out // 86400).astype(int)).u.sum()
    lo_b, hi_b = int(B0.t_in.min() // 86400), int(B0.t_out.max() // 86400)
    pr(f"  наш набір B0 (як у боті), {pd.Timestamp(lo_b * 86400, unit='s'):%d.%m.%Y}–{pd.Timestamp(hi_b * 86400, unit='s'):%d.%m.%Y}: {dstat(bset.reindex(range(lo_b, hi_b + 1), fill_value=0.0))}")
    res = {}
    for nm_, kw in (("усі монети G=1", dict(G=1.0)), ("усі монети G=0,5", dict(G=0.5)), ("топ-10 G=0,5", dict(G=0.5, N=10)), ("топ-5 G=0,5", dict(G=0.5, N=5)),
                    ("топ-5 G=0,25", dict(G=0.25, N=5)), ("лише SHORT топ-5 G=0,5", dict(G=0.5, N=5, side=-1)), ("лише LONG топ-5 G=0,5", dict(G=0.5, N=5, side=1)),
                    ("лише коли BTC 20д ≤ −10%, усі G=1", dict(G=1.0, regime=-0.10)), ("лише коли BTC 20д ≤ −10%, топ-5 G=0,5", dict(G=0.5, N=5, regime=-0.10))):
        p, npz = tsm(**kw); res[nm_] = p
        e1 = p[p.index < int(pd.Timestamp("2025-01-01").timestamp() // 86400)]; e2 = p[p.index >= int(pd.Timestamp("2025-01-01").timestamp() // 86400)]
        pr(f"  TSM {nm_} (у середньому {npz:.0f} монет): 2022–26 {dstat(p)}")
        pr(f"      2022–24 ${e1.sum():+,.0f} | 2025–26 ${e2.sum():+,.0f}")
        both = bset.reindex(range(lo_b, hi_b + 1), fill_value=0.0) + p.reindex(range(lo_b, hi_b + 1), fill_value=0.0)
        pr(f"      РАЗОМ з набором: {dstat(both)}")
    p = res["усі монети G=1"]; bs = bset.reindex(p.index, fill_value=0.0)
    wk = lambda s_: s_.groupby(s_.index // 7).sum()
    pr(f"  кореляція тижнів TSM і набору: {wk(p).corr(wk(bs)):+.2f}")
    pr(f"  тижні, коли набір у мінусі (< −$50): TSM у середньому ${wk(p)[wk(bs) < -50].mean():+.0f} ({(wk(bs) < -50).sum()} тижнів)")
    for nm_ in ("усі монети G=1", "топ-5 G=0,5"):
        q_ = res[nm_]; q_ = q_[bc20.reindex(q_.index).fillna(0).to_numpy() <= -0.15]
        pr(f"  {nm_}: дні, коли BTC за 20 днів ≤ −15%: ${q_.sum():+,.0f} за {len(q_)} днів")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v50:", exc); traceback.print_exc()

# ---------- v51 ТИЖНЕВА КАРТА З ФАНДИНГОМ (13.12.2026, власниця: «так») — записано ДО запуску ----------
# Те саме, що v50, плюс справжній фандинг Binance (data.binance.vision fundingRate, кожні 8 год): LONG платить rate × позиція, SHORT отримує (і навпаки при rate < 0).
pr("\n=== v51 ТИЖНЕВА КАРТА З ФАНДИНГОМ ===")
try:
    def fr(j):
        s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{ym}.zip"); out = []
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for ln in z.read(z.namelist()[0]).decode().splitlines()[1:]:
                p = ln.split(",")
                try: out.append((int(p[0]) // 1000 // 86400, float(p[-1])))
                except Exception: pass
        return s, out
    fj = []
    for s in DC.columns:
        d = dt.date(2022, 1, 1)
        while d <= dt.date(2026, 11, 1): fj.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    FR = {}
    with ThreadPoolExecutor(32) as ex:
        for s, r in ex.map(fr, fj): FR.setdefault(s, []).extend(r)
    FD = pd.DataFrame({s: pd.DataFrame(v, columns=["d", "r"]).groupby("d").r.sum() for s, v in FR.items() if v}).reindex(index=DC.index, columns=DC.columns).fillna(0.0)
    pr(f"  фандинг: {sum(1 for v in FR.values() if v)} монет; середній за добу {100 * FD.stack().mean():.3f}%")
    def tsmf(G, N=None, regime=None, side=None):
        pnl = pd.Series(0.0, index=DC.index); fpn = pd.Series(0.0, index=DC.index); w_old = pd.Series(0.0, index=DC.columns)
        days = [d for d in DC.index if (d + 3) % 7 == 0]
        for k, d in enumerate(days):
            w = pd.Series(0.0, index=DC.columns)
            if d - 1 in M30.index and (regime is None or bc20.get(d - 1, 0) <= regime):
                sig = np.sign(M30.loc[d - 1]); vol = VO.loc[d - 1]; sc = (M30.loc[d - 1].abs() / vol).replace([np.inf, -np.inf], np.nan)
                m = sig.notna() & vol.notna() & (vol > 0) & sc.notna() & (sig != 0)
                if side is not None: m &= (sig == side)
                cand = sc[m]
                if N: cand = cand.sort_values(ascending=False).iloc[:N]
                if len(cand): raw = sig[cand.index] / vol[cand.index]; w[cand.index] = raw / raw.abs().sum() * G
            cost_ = (w - w_old).abs().sum() * 4000 * 0.0015; w_old = w
            d_end = days[k + 1] if k + 1 < len(days) else DC.index[-1] + 1
            for t in range(d, d_end):
                if t in RT.index:
                    pnl[t] += float((w * RT.loc[t].fillna(0.0)).sum()) * 4000; fpn[t] -= float((w * FD.loc[t]).sum()) * 4000
            if d in pnl.index: pnl[d] -= cost_
        return pnl, fpn
    for nm_, kw in (("усі монети G=1", dict(G=1.0)), ("усі монети G=0,5", dict(G=0.5)), ("топ-10 G=0,5", dict(G=0.5, N=10)), ("топ-5 G=0,5", dict(G=0.5, N=5))):
        p, f_ = tsmf(**kw); tot = p + f_
        e1 = tot[tot.index < int(pd.Timestamp("2025-01-01").timestamp() // 86400)]; e2 = tot[tot.index >= int(pd.Timestamp("2025-01-01").timestamp() // 86400)]
        pr(f"  TSM {nm_}: без фандингу ${p.sum():+,.0f} · фандинг ${f_.sum():+,.0f} · " + " ".join(f"{y}:{v:+,.0f}" for y, v in f_.groupby(pd.to_datetime(f_.index * 86400, unit='s').year).sum().items()))
        pr(f"      З ФАНДИНГОМ 2022–26: {dstat(tot)}")
        pr(f"      2022–24 ${e1.sum():+,.0f} | 2025–26 ${e2.sum():+,.0f}")
        both = bset.reindex(range(lo_b, hi_b + 1), fill_value=0.0) + tot.reindex(range(lo_b, hi_b + 1), fill_value=0.0)
        pr(f"      РАЗОМ з набором: {dstat(both)}")
        q_ = tot[bc20.reindex(tot.index).fillna(0).to_numpy() <= -0.15]; pr(f"      дні BTC 20д ≤ −15%: ${q_.sum():+,.0f} за {len(q_)} днів")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v51:", exc); traceback.print_exc()

# ---------- v52 ПАРА «МОНЕТА/BTC» (13.12.2026, власниця: «шукай інші варіанти угод, перевіряй на історії») — записано ДО запуску ----------
# ЗОВНІШНЄ (парна торгівля / relative value), ГІПОТЕЗА. Ті самі 3 рукави СВІНГу + MA200 (пробій 20 барів, RSI2 10/90, Болінджер 20/2), стоп 3×ATR, ціль 6R (і 3R), ≤60 барів,
# одна позиція на пару, але на графіку ВІДНОШЕННЯ монета/BTC. Угода = дві ноги однакового розміру: LONG монета + SHORT BTC (або навпаки). Ризик $10.
# Бари відношення будуємо з годинних закриттів (макс/мін закриттів — спрощення, ГІПОТЕЗА). Комісія і прослизання — подвійні (дві ноги). Фандинг не враховано.
# Вибір не робимо: показуємо всі варіанти; 2022–24 | 2025–26; разом з набором B0; дні BTC 20д ≤ −15%; угод за останні 60 днів.
pr("\n=== v52 ПАРА МОНЕТА/BTC ===")
try:
    bt_ = H1["BTCUSDT"]; bmap = dict(zip(bt_[:, 0].astype(np.int64), bt_[:, 3]))
    def pstat(u, lo=None):
        u = u.sort_index() if lo is None else u[u.index >= lo].sort_index()
        if not len(u): return "немає"
        eq = 4000 + u.cumsum().to_numpy(); pk = np.maximum.accumulate(np.r_[4000, eq])[1:]
        mo = u.groupby(pd.to_datetime(u.index * 86400, unit="s").to_period("M")).sum(); yr = u.groupby(pd.to_datetime(u.index * 86400, unit="s").year).sum()
        return f"${u.sum():+,.0f} · падіння ${(eq - pk).min():,.0f} · найгірший місяць ${mo.min():+,.0f} · мінусових місяців {100 * (mo < 0).mean():.0f}% · " + " ".join(f"{y}:{v:+,.0f}" for y, v in yr.items())
    RB = {}
    for s, a_ in H1.items():
        if s == "BTCUSDT": continue
        t_ = a_[:, 0].astype(np.int64); bc_ = np.array([bmap.get(int(x), np.nan) for x in t_]); m_ = ~np.isnan(bc_) & (t_ >= int(pd.Timestamp("2021-09-01").timestamp()))
        if m_.sum() < 24 * 400: continue
        RB[s] = pd.Series(a_[m_, 3] / bc_[m_], index=t_[m_])
    pr(f"  пар: {len(RB)}")
    def pairs(per_, tpR, arms=("don", "rsi", "bol")):
        rows = []
        for s, rs in RB.items():
            g = rs.groupby(rs.index // per_ * per_).agg(["first", "max", "min", "last"]); t = g.index.to_numpy(); o, h, l, c = (g[k].to_numpy(float) for k in ("first", "max", "min", "last")); n = len(c)
            if n < 260: continue
            pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy(); m200 = pd.Series(c).rolling(200).mean().to_numpy()
            up, dn = c > m200, c < m200; hi20 = pd.Series(h).rolling(20).max().shift(1).to_numpy(); lo20 = pd.Series(l).rolling(20).min().shift(1).to_numpy()
            d_ = np.diff(c, prepend=c[0]); upm = pd.Series(np.where(d_ > 0, d_, 0)).ewm(alpha=0.5, adjust=False).mean(); dnm = pd.Series(np.where(d_ < 0, -d_, 0)).ewm(alpha=0.5, adjust=False).mean()
            r2 = (100 - 100 / (1 + upm / dnm.replace(0, np.nan))).to_numpy(); mb = pd.Series(c).rolling(20).mean().to_numpy(); sb = pd.Series(c).rolling(20).std().to_numpy()
            ev_ = lambda st: (np.nan_to_num(st.astype(float)) > 0) & ~np.r_[False, np.nan_to_num(st.astype(float))[:-1] > 0]
            Lm = np.zeros(n, bool); Sm = np.zeros(n, bool); arm = np.array([""] * n, dtype=object)
            for nm, Lx, Sx in (("bol", ev_((c < mb - 2 * sb) & up), ev_((c > mb + 2 * sb) & dn)), ("rsi", ev_((r2 < 10) & up), ev_((r2 > 90) & dn)), ("don", ev_(c > hi20) & up, ev_(c < lo20) & dn)):
                if nm not in arms: continue
                arm[Lx | Sx] = nm; Lm |= Lx; Sm |= Sx
            i = 201
            while i < n - 2:
                if Lm[i] == Sm[i] or not A[i] > 0: i += 1; continue
                sd = 1 if Lm[i] else -1; e = o[i + 1]; risk = 3 * A[i]; rp = risk / e
                if rp < 0.002: i += 1; continue
                res = None; why = "time"; j = i + 1
                while j < n and j <= i + 60:
                    if sd * ((l[j] if sd > 0 else h[j]) - e) / risk <= -1: res = -1.0; why = "sl"; break
                    if sd * ((h[j] if sd > 0 else l[j]) - e) / risk >= tpR: res = tpR; why = "tp"; break
                    j += 1
                jj = min(j, n - 1)
                if res is None: res = sd * (c[jj] - e) / risk
                res -= 2 * (FEE + SLP + (SLP if why == "sl" else 0.0)) / rp
                rows.append((s, sd, int(t[i + 1]), int(t[jj] + per_), 10 * res, arm[i], why))
                i = max(j, i + 1)
        return pd.DataFrame(rows, columns=["sym", "side", "t_in", "t_out", "u", "arm", "why"])
    bset_ = B0.groupby((B0.t_out // 86400).astype(int)).u.sum(); lo_b = int(B0.t_in.min() // 86400); hi_b = int(B0.t_out.max() // 86400)
    pr(f"  набір B0 сам: {pstat(bset_.reindex(range(lo_b, hi_b + 1), fill_value=0.0))}")
    y25 = int(pd.Timestamp("2025-01-01").timestamp()); y22 = int(pd.Timestamp("2022-01-01").timestamp()); t_last = max(int(a_[-1, 0]) for a_ in H1.values())
    bc20_ = (BDD.c / BDD.c.shift(20) - 1)
    for nm_, per_, tpR in (("4 год, ціль 6R", 14400, 6.0), ("4 год, ціль 3R", 14400, 3.0), ("день, ціль 6R", 86400, 6.0), ("день, ціль 3R", 86400, 3.0)):
        P = pairs(per_, tpR); P = P[P.t_in >= y22]
        if not len(P): pr(f"  {nm_}: угод немає"); continue
        du = P.groupby((P.t_out // 86400).astype(int)).u.sum()
        a1, a2 = P[P.t_in < y25], P[P.t_in >= y25]
        pr(f"  {nm_}: угод {len(P)} ({len(P) / ((P.t_in.max() - P.t_in.min()) / 86400 / 30.4):.1f}/міс.), у плюсі {100 * (P.u > 0).mean():.0f}%, на угоду ${P.u.mean():+.2f}")
        pr(f"      2022–26 {pstat(du)}")
        pr(f"      2022–24 ${a1.u.sum():+,.0f} ({len(a1)}, ${a1.u.mean():+.2f}) | 2025–26 ${a2.u.sum():+,.0f} ({len(a2)}, ${a2.u.mean():+.2f})")
        for sd, snm in ((1, "LONG монета/SHORT BTC"), (-1, "SHORT монета/LONG BTC")):
            q = P[P.side == sd]; q1, q2 = q[q.t_in < y25], q[q.t_in >= y25]
            pr(f"      {snm}: {len(q)} угод ${q.u.sum():+,.0f} · 2022–24 ${q1.u.mean():+.2f} | 2025–26 ${q2.u.mean():+.2f}")
        for an in ("don", "rsi", "bol"):
            q = P[P.arm == an]; q1, q2 = q[q.t_in < y25], q[q.t_in >= y25]
            if len(q): pr(f"      рукав {an}: {len(q)} угод ${q.u.sum():+,.0f} · 2022–24 ${q1.u.mean():+.2f} | 2025–26 ${q2.u.mean():+.2f}")
        both = bset_.reindex(range(lo_b, hi_b + 1), fill_value=0.0) + du.reindex(range(lo_b, hi_b + 1), fill_value=0.0)
        pr(f"      РАЗОМ з набором: {pstat(both)}")
        wk = lambda s_: s_.groupby(s_.index // 7).sum(); bs_ = bset_.reindex(range(lo_b, hi_b + 1), fill_value=0.0); dd_ = du.reindex(range(lo_b, hi_b + 1), fill_value=0.0)
        pr(f"      кореляція тижнів з набором {wk(dd_).corr(wk(bs_)):+.2f}; тижні набору < −$50: пари ${wk(dd_)[wk(bs_) < -50].mean():+.0f}")
        cr = P[bc20_.reindex((P.t_in // 86400).astype(int)).fillna(0).to_numpy() <= -0.15]
        pr(f"      входи, коли BTC 20д ≤ −15%: {len(cr)} угод ${cr.u.sum():+,.0f} (${cr.u.mean() if len(cr) else 0:+.2f})")
        rc_ = P[P.t_in >= t_last - 60 * 86400]; pr(f"      за останні 60 днів даних: {len(rc_)} угод ${rc_.u.sum():+,.0f}")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v52:", exc); traceback.print_exc()

# ---------- v53 ДИВЕРГЕНЦІЯ CVD НА РАХУНКУ $4000 (17.12.2026, власниця: «Перевір») — записано ДО запуску ----------
# Ідея — матеріал власниці (канал Sync & Trade), числа — ГІПОТЕЗА (як cvd_lab.py, журнал FF). CVD = накопичена (купівлі ринком − продажі ринком), taker_buy з klines Binance.
# Сигнал: ведмежа дивергенція ЗА ТРЕНДОМ (ціна нижче MA200): два сусідні максимуми (k=3) за 5–60 барів, ціна вищий максимум, CVD нижчий → SHORT на відкритті після підтвердження.
# Стоп 2×ATR(14), ціль 6R, ≤48 барів, одна позиція на монету, комісія 0,10% + прослизання, ризик $10 (і $5). ТФ 1h і 4h. Монети — крипто з набору СВІНГу.
# Показуємо: окремо 2022–24 | 2025–26; разом з набором B0 (прибуток, падіння, найгірший місяць); перетин із СВІНГ SHORT набору; як фільтр для СВІНГ SHORT набору (дивергенція за 48 год до входу).
pr("\n=== v53 ДИВЕРГЕНЦІЯ CVD НА РАХУНКУ ===")
try:
    def klt(j):
        s, ym = j; raw = get(f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{ym}.zip"); out = []
        if raw:
            for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s}-1h-{ym}.csv").decode().splitlines():
                p = ln.split(",")
                try: out.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5]), float(p[9])))
                except Exception: pass
        return s, out
    TRAD = {"XAUUSDT", "XAGUSDT", "XPTUSDT", "XPDUSDT", "CLUSDT", "BZUSDT", "NATGASUSDT", "COPPERUSDT", "NVDAUSDT", "TSLAUSDT", "SPCXUSDT", "MSTRUSDT", "COINUSDT"}
    CS = [s for s in SYMS if s not in TRAD]
    jt = []
    for s in CS:
        d = dt.date(2021, 9, 1)
        while d <= dt.date(2026, 11, 1): jt.append((s, d.strftime("%Y-%m"))); d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    HT = {}
    with ThreadPoolExecutor(32) as ex:
        for s, r in ex.map(klt, jt): HT.setdefault(s, []).extend(r)
    HT = {s: np.array(sorted(set(v))) for s, v in HT.items() if len(v) > 5000}
    pr(f"  монет з даними купівель ринком: {len(HT)}")
    def cvd_trades(per_, risk=10.0):
        rows = []
        for s, a in HT.items():
            df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t")
            if per_ > 3600: df = df.groupby(df.t // per_ * per_).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum")).reset_index(drop=True)
            t, o, h, l, c, v, tb = (df[k].to_numpy() for k in ("t", "o", "h", "l", "c", "v", "tb")); n = len(c)
            cv = np.cumsum(2 * tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
            hp = [i for i in range(3, n - 3) if h[i] == h[i - 3:i + 4].max()]; busy = -1
            for a_, b_ in zip(hp[:-1], hp[1:]):
                i = b_ + 3
                if not 5 <= b_ - a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i + 1 >= n or i <= busy or not A[i] > 0 or np.isnan(m2[i]) or not c[i] < m2[i]: continue
                e = o[i + 1]; rk = 2 * A[i]; r = None; j = i + 1
                while j < min(n, i + 49):
                    if h[j] >= e + rk: r = -1.0; break
                    if l[j] <= e - 6 * rk: r = 6.0; break
                    j += 1
                jj = min(j, n - 1)
                if r is None: r = (e - c[jj]) / rk
                rows.append(("CVD", s, -1, float(t[i + 1]), float(t[jj] + per_), risk * (r - cost("sl" if r <= -1 else "tp", rk / e)), int(pd.Timestamp(t[i + 1], unit="s").year)))
                busy = jj
        return pd.DataFrame(rows, columns=["src", "sym", "side", "t_in", "t_out", "u", "yr"])
    y25 = pd.Timestamp("2025-01-01").timestamp()
    def ust(u):
        u = u.sort_index(); eq = 4000 + u.cumsum().to_numpy(); pk = np.maximum.accumulate(np.r_[4000, eq])[1:]
        mo = u.groupby(pd.to_datetime(u.index * 86400, unit="s").to_period("M")).sum(); yr = u.groupby(pd.to_datetime(u.index * 86400, unit="s").year).sum()
        return f"${u.sum():+,.0f} · падіння ${(eq - pk).min():,.0f} · найгірший місяць ${mo.min():+,.0f} · мінусових місяців {100 * (mo < 0).mean():.0f}% · " + " ".join(f"{y}:{v_:+,.0f}" for y, v_ in yr.items())
    lo_b, hi_b = int(B0.t_in.min() // 86400), int(B0.t_out.max() // 86400); rng_ = range(lo_b, hi_b + 1)
    bs = B0.groupby((B0.t_out // 86400).astype(int)).u.sum().reindex(rng_, fill_value=0.0)
    pr(f"  набір B0 сам: {ust(bs)}")
    nsym = lambda x: str(x).upper().replace("USDT", "") + "USDT"
    swS = B0[(B0.src == "СВІНГ") & (B0.side < 0)].copy() if "sym" in B0.columns else B0.iloc[0:0]
    for per_, nm in ((3600, "1 год"), (14400, "4 год")):
        for rk_ in (10.0, 5.0):
            P = cvd_trades(per_, rk_); P = P[P.t_in >= pd.Timestamp("2022-01-01").timestamp()]
            if not len(P): pr(f"  {nm} ${rk_:.0f}: угод немає"); continue
            a1, a2 = P[P.t_in < y25], P[P.t_in >= y25]
            du = P.groupby((P.t_out // 86400).astype(int)).u.sum()
            pr(f"  CVD SHORT {nm}, ризик ${rk_:.0f}: угод {len(P)} ({len(P) / ((P.t_in.max() - P.t_in.min()) / 86400 / 30.4):.1f}/міс.), у плюсі {100 * (P.u > 0).mean():.0f}%, ${P.u.mean():+.2f}/угоду · 2022–24 ${a1.u.mean():+.2f} ({len(a1)}) | 2025–26 ${a2.u.mean():+.2f} ({len(a2)})")
            pr(f"      окремо 2022–26: {ust(du)}")
            pr(f"      РАЗОМ з набором (2024–26): {ust(bs + du.reindex(rng_, fill_value=0.0))}")
            if rk_ == 10.0 and len(swS):
                ss = swS.assign(k=swS.sym.map(nsym)); tin = ss.groupby("k").t_in.apply(lambda x: np.sort(x.to_numpy())).to_dict()
                ov = np.array([bool(len(tin.get(s, [])) and np.any(np.abs(tin[s] - ti) <= 48 * 3600)) for s, ti in zip(P.sym, P.t_in)])
                Q = P[~ov]; dq = Q.groupby((Q.t_out // 86400).astype(int)).u.sum()
                pr(f"      збігаються зі СВІНГ SHORT набору (±48 год, та сама монета): {100 * ov.mean():.0f}%; без збігів: {len(Q)} угод ${Q.u.mean():+.2f} → разом з набором: {ust(bs + dq.reindex(rng_, fill_value=0.0))}")
                cvd_t = P.groupby("sym").t_in.apply(lambda x: np.sort(x.to_numpy())).to_dict()
                had = np.array([bool(len(cvd_t.get(k, [])) and np.any((ti - cvd_t[k] >= 0) & (ti - cvd_t[k] <= 48 * 3600))) for k, ti in zip(ss.k, ss.t_in)])
                h1, h0 = ss[had], ss[~had]
                pr(f"      як позначка до СВІНГ SHORT набору: з дивергенцією CVD за 48 год до входу {len(h1)} угод ${h1.u.mean() if len(h1) else 0:+.2f} (2024 ${h1[h1.t_in < y25].u.mean() if len(h1[h1.t_in < y25]) else 0:+.2f} | 2025–26 ${h1[h1.t_in >= y25].u.mean() if len(h1[h1.t_in >= y25]) else 0:+.2f}) · без {len(h0)} угод ${h0.u.mean():+.2f} (2024 ${h0[h0.t_in < y25].u.mean():+.2f} | 2025–26 ${h0[h0.t_in >= y25].u.mean():+.2f})")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v53:", exc); traceback.print_exc()

# ---------- v54 ПОВТОРНИЙ ВХІД SHORT ПІСЛЯ СТОПА СВІНГУ НА РАХУНКУ $4000 (17.12.2026, власниця: «порахуй спочатку») — записано ДО запуску ----------
# Правило (журнал FN, sw_reentry_cvd_lab IN 72h): угода СВІНГ SHORT набору B0 закрилась стопом (high ≥ вхід + 3×ATR14 4h) → протягом 72 год 1h-закриття назад НИЖЧЕ ціни першого входу →
# повторний SHORT за цим закриттям; стоп = найвища точка після стопа + 0,1×ATR; ціль = початкова (вхід − 18×ATR); до 240 год; ризик $10; комісія як у лабі. Один повтор на стоп.
# Варіант «без CVD»: не робити повтор, якщо за 24 год до ПЕРШОГО входу була бичача дивергенція CVD на 1h (дані HT з v53). Також LONG-дзеркало — для довідки.
pr("\n=== v54 ПОВТОРНИЙ ВХІД ПІСЛЯ СТОПА СВІНГУ ===")
try:
    def bull_div_times(s):
        a = HT.get(s)
        if a is None: return np.array([])
        df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t"); t, l, h, v, tb = (df[k].to_numpy() for k in ("t", "l", "h", "v", "tb")); cv = np.cumsum(2 * tb - v); n = len(l)
        lp = [i for i in range(3, n - 3) if l[i] == l[i - 3:i + 4].min()]; hp = [i for i in range(3, n - 3) if h[i] == h[i - 3:i + 4].max()]
        bu = [t[b + 3] + 3600 for a_, b in zip(lp[:-1], lp[1:]) if 5 <= b - a_ <= 60 and l[b] < l[a_] and cv[b] > cv[a_]]
        be = [t[b + 3] + 3600 for a_, b in zip(hp[:-1], hp[1:]) if 5 <= b - a_ <= 60 and h[b] > h[a_] and cv[b] < cv[a_]]
        return np.array(bu), np.array(be)
    DV = {s: bull_div_times(s) for s in HT}
    swB = B0[(B0.src == "СВІНГ")].copy()
    rows = []
    for r in swB.itertuples():
        s = str(r.sym).upper(); s = s if s.endswith("USDT") else s + "USDT"; a_ = H1.get(s)
        if a_ is None: continue
        t, h, l, c = a_[:, 0], a_[:, 1], a_[:, 2], a_[:, 3]; i0 = int(np.searchsorted(t, r.t_in))
        if i0 < 60 or i0 >= len(t) - 2: continue
        g4 = pd.DataFrame({"t": t[:i0], "h": h[:i0], "l": l[:i0], "c": c[:i0]}); g4 = g4.groupby(g4.t // 14400).agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).tail(30)
        pc = g4.c.shift(1); A = float(pd.concat([g4.h - g4.l, (g4.h - pc).abs(), (g4.l - pc).abs()], axis=1).max(axis=1).tail(14).mean())
        sd = int(r.side); e = float(c[i0 - 1]); slp = e - sd * 3 * A; tp = e + sd * 18 * A
        if not A > 0 or r.u >= 0: continue
        k = None
        for j in range(i0, min(len(t), int(np.searchsorted(t, r.t_out)) + 2)):
            if (h[j] >= slp) if sd < 0 else (l[j] <= slp): k = j; break
        if k is None: continue
        ext = h[k] if sd < 0 else l[k]; ent = None
        for j in range(k + 1, min(len(t) - 1, k + 73)):
            ext = max(ext, h[j]) if sd < 0 else min(ext, l[j])
            if (c[j] < e) if sd < 0 else (c[j] > e): ent = j; break
        if ent is None: continue
        e2 = float(c[ent]); sl2 = ext + 0.1 * A if sd < 0 else ext - 0.1 * A; rk = abs(e2 - sl2)
        if rk <= 0 or rk / e2 > 0.3: continue
        res = None; jx = min(len(t) - 1, ent + 240)
        for j in range(ent + 1, jx + 1):
            if (h[j] >= sl2) if sd < 0 else (l[j] <= sl2): res = -1.0; jx = j; break
            if (l[j] <= tp) if sd < 0 else (h[j] >= tp): res = abs(tp - e2) / rk; jx = j; break
        if res is None: res = sd * (c[jx] - e2) / rk
        dv = DV.get(s); opp = dv[0] if (dv and sd < 0) else (dv[1] if dv else np.array([]))
        o1 = bool(len(opp) and np.any((opp <= r.t_in) & (opp > r.t_in - 86400)))
        rows.append(dict(src="ПОВТОР ВХОДУ", sym=s, side=sd, t_in=float(t[ent]) + 3600, t_out=float(t[jx]) + 3600, u=10 * (res - cost("sl" if res <= -1 else "tp", rk / e2)), o1=o1, yr=int(pd.Timestamp(t[ent], unit="s").year)))
    RE = pd.DataFrame(rows)
    y25 = pd.Timestamp("2025-01-01").timestamp(); lo_b, hi_b = int(B0.t_in.min() // 86400), int(B0.t_out.max() // 86400); rng_ = range(lo_b, hi_b + 1)
    def ust2(u):
        u = u.sort_index(); eq = 4000 + u.cumsum().to_numpy(); pk = np.maximum.accumulate(np.r_[4000, eq])[1:]
        mo = u.groupby(pd.to_datetime(u.index * 86400, unit="s").to_period("M")).sum(); yr = u.groupby(pd.to_datetime(u.index * 86400, unit="s").year).sum()
        return f"${u.sum():+,.0f} · падіння ${(eq - pk).min():,.0f} · найгірше від рахунку {100 * ((eq - pk) / pk).min():.0f}% · найгірший місяць ${mo.min():+,.0f} · мінусових місяців {100 * (mo < 0).mean():.0f}% · " + " ".join(f"{y}:{v_:+,.0f}" for y, v_ in yr.items())
    bs = B0.groupby((B0.t_out // 86400).astype(int)).u.sum().reindex(rng_, fill_value=0.0)
    pr(f"  набір B0 сам: {ust2(bs)}")
    pr(f"  стопів СВІНГу в наборі: {int((swB.u < 0).sum())}; повторних входів: {len(RE)}")
    for nm, m in (("SHORT, усі", (RE.side < 0)), ("SHORT, без бичачої CVD перед першим входом", (RE.side < 0) & ~RE.o1), ("SHORT, лише після бичачої CVD", (RE.side < 0) & RE.o1),
                  ("LONG, усі (довідка)", (RE.side > 0)), ("SHORT без CVD + LONG", ((RE.side < 0) & ~RE.o1) | (RE.side > 0))):
        q = RE[m]
        if not len(q): pr(f"  {nm}: немає"); continue
        q1, q2 = q[q.t_in < y25], q[q.t_in >= y25]; dq = q.groupby((q.t_out // 86400).astype(int)).u.sum().reindex(rng_, fill_value=0.0)
        pr(f"  {nm}: {len(q)} входів ({len(q) / max(1, (hi_b - lo_b) / 30.4):.1f}/міс.), ${q.u.mean():+.2f}/вхід, у плюсі {100 * (q.u > 0).mean():.0f}% · 2024 ${q1.u.mean() if len(q1) else 0:+.2f} ({len(q1)}) | 2025–26 ${q2.u.mean() if len(q2) else 0:+.2f} ({len(q2)})")
        pr(f"      РАЗОМ з набором: {ust2(bs + dq)}")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v54:", exc); traceback.print_exc()

# ---------- v55 ЗАГАЛЬНА КАРТИНА З УСІМА ЗНАХІДКАМИ (18.12.2026, власниця: «напиши простою мовою… скільки сигналів на день, прибуток і просадка з усім») — записано ДО запуску ----------
# Набір B0 (як у боті до 17.12) + 💠 ДИВЕРГЕНЦІЯ (FH/FR/FU: BTC за добу ≤ +0,44%, без слабких і «вигорілих», TOP $10 / решта $5, 4h, стоп 2×ATR, ціль 6R, до 8 діб)
# + 🔁 ПОВТОРНИЙ ВХІД SHORT (v54, без бичачої CVD) + пропозиції FW для СВІНГу: (а) пачки 10+ у пн/вт/сб/нд не надсилати; (б) «ОБЕРЕЖНО» (біткоїн за добу проти) — ризик $5.
pr("\n=== v55 ЗАГАЛЬНА КАРТИНА ===")
try:
    bt_h = H1["BTCUSDT"]; bts = pd.Series(bt_h[:, 3], index=bt_h[:, 0].astype(np.int64)); b24s = (bts / bts.shift(24) - 1)
    bdd = BDD.c; b1d = (bdd / bdd.shift(1) - 1)
    def cv_all():
        rows = []
        for s, a in HT.items():
            df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t")
            df = df.groupby(df.t // 14400 * 14400).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), tb=("tb", "sum")).reset_index(drop=True)
            t, o, h, l, c, v, tb = (df[k].to_numpy() for k in ("t", "o", "h", "l", "c", "v", "tb")); n = len(c)
            cv = np.cumsum(2 * tb - v); pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy()
            vm = pd.Series(v).rolling(60).mean().to_numpy(); hp = [i for i in range(3, n - 3) if h[i] == h[i - 3:i + 4].max()]; busy = -1
            for a_, b_ in zip(hp[:-1], hp[1:]):
                i = b_ + 3
                if not 5 <= b_ - a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i + 1 >= n or i <= busy or not A[i] > 0 or np.isnan(m2[i]) or not c[i] < m2[i]: continue
                dd_ = int(t[i] // 86400); b1 = b1d.get(dd_, np.nan)
                hh = h[b_] / h[a_] - 1; cd = (cv[a_] - cv[b_]) / (vm[i] + 1e-9)
                if not b1 == b1 or b1 > 0.0044 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
                top = (hh >= 0.06 and cd >= 0.177) or (b1 <= -0.0102 and (hh >= 0.03 or cd >= 0.177)); rk_usd = 10.0 if top else 5.0
                e = o[i + 1]; rk = 2 * A[i]; r = None; j = i + 1
                while j < min(n, i + 49):
                    if h[j] >= e + rk: r = -1.0; break
                    if l[j] <= e - 6 * rk: r = 6.0; break
                    j += 1
                jj = min(j, n - 1)
                if r is None: r = (e - c[jj]) / rk
                rows.append(("ДИВЕРГЕНЦІЯ", s, -1, float(t[i + 1]), float(t[jj] + 14400), rk_usd * (r - cost("sl" if r <= -1 else "tp", rk / e)), int(pd.Timestamp(t[i + 1], unit="s").year), bool(top)))
                busy = jj
        return pd.DataFrame(rows, columns=["src", "sym", "side", "t_in", "t_out", "u", "yr", "top"])
    CVt = cv_all()
    REt = RE[(RE.side < 0) & ~RE.o1][["src", "sym", "side", "t_in", "t_out", "u", "yr"]].copy() if len(RE) else pd.DataFrame(columns=["src", "sym", "side", "t_in", "t_out", "u", "yr"])
    lo_b, hi_b = int(B0.t_in.min() // 86400), int(B0.t_out.max() // 86400); rng_ = range(lo_b, hi_b + 1)
    CVt = CVt[(CVt.t_in >= lo_b * 86400) & (CVt.t_in <= hi_b * 86400)]; REt = REt[(REt.t_in >= lo_b * 86400)]
    B1 = B0[["src", "sym", "side", "t_in", "t_out", "u", "yr"]].copy()
    sw = (B1.src == "СВІНГ"); k_ = B1[sw].groupby(["t_in", "side"]).sym.transform("size").reindex(B1.index).fillna(0)
    wd = pd.to_datetime(B1.t_in, unit="s").dt.day_of_week; badpack = sw & (k_ >= 10) & ~wd.isin([2, 3, 4])
    b24v = np.array([b24s.get(int(x // 3600 * 3600) - 3600, np.nan) for x in B1.t_in]); care = sw & (b24v * B1.side.to_numpy() < 0)
    def show(nm, d):
        u = d.groupby((d.t_out // 86400).astype(int)).u.sum().reindex(rng_, fill_value=0.0); eq = 4000 + u.cumsum().to_numpy(); pk = np.maximum.accumulate(np.r_[4000, eq])[1:]
        mo = u.groupby(pd.to_datetime(u.index * 86400, unit="s").to_period("M")).sum(); yr = u.groupby(pd.to_datetime(u.index * 86400, unit="s").year).sum(); days = (hi_b - lo_b + 1)
        pr(f"  {nm}: угод {len(d)} ({len(d) / days:.1f} на день) · ${u.sum():+,.0f} · падіння ${(eq - pk).min():,.0f} ({100 * ((eq - pk) / pk).min():.0f}% від рахунку) · найгірший місяць ${mo.min():+,.0f} · мінусових місяців {100 * (mo < 0).mean():.0f}% · " + " ".join(f"{y}:{v_:+,.0f}" for y, v_ in yr.items()))
        pr("      за видами: " + " · ".join(f"{k} {len(g)} (${g.u.sum():+,.0f})" for k, g in d.groupby("src")))
    show("1 набір як був до 17.12", B1)
    show("2 + ДИВЕРГЕНЦІЯ", pd.concat([B1, CVt]))
    show("3 + ДИВЕРГЕНЦІЯ + ПОВТОРНИЙ ВХІД (як зараз у боті)", pd.concat([B1, CVt, REt]))
    B2 = B1[~badpack].copy(); show("4 = 3, але СВІНГ-пачки в пн/вт/сб/нд не надсилати", pd.concat([B2, CVt, REt]))
    B3 = B1[~badpack].copy(); B3.loc[care[~badpack].to_numpy(), "u"] = B3.loc[care[~badpack].to_numpy(), "u"] / 2
    show("5 = 4 + «ОБЕРЕЖНО» СВІНГ з ризиком $5", pd.concat([B3, CVt, REt]))
    pr(f"  довідка: СВІНГ-пачок у слабкі дні {int(badpack.sum())} (${B1.u[badpack].sum():+,.0f}); «ОБЕРЕЖНО» {int(care.sum())} (${B1.u[care].sum():+,.0f})")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v55:", exc); traceback.print_exc()

# ---------- v56 ОДНА МОНЕТА — КІЛЬКА УГОД ОДНОЧАСНО (18.12.2026, власниця: «у звірці по одній монеті багато записів… чи дає це перевагу, кращий вхід, меншу просадку?») — записано ДО запуску ----------
# База — крок 4 з v55 (як зараз у боті). Для кожної угоди: скільки вже відкрито по тій самій монеті в той самий бік / в протилежний (будь-яка стратегія).
# Варіанти на $4000: A як зараз; B не брати, якщо по монеті вже відкрита угода в той самий бік; C такі «другі» — $5 замість повного ризику; D не брати, якщо відкрита протилежна;
# E другі в той самий бік лише від іншої стратегії. Критерій «краще» — прибуток не менший І падіння менше, або плюс у 2024 і в 2025–26 окремо. ГІПОТЕЗА.
pr("\n=== v56 ОДНА МОНЕТА — КІЛЬКА УГОД ===")
try:
    D4 = pd.concat([B2, CVt, REt]).copy(); D4["coin"] = D4.sym.astype(str).str.replace("USDT", "", regex=False).str.upper()
    D4 = D4.sort_values("t_in", kind="stable").reset_index(drop=True)
    def tag(d, mode):
        keep = np.ones(len(d), bool); mult = np.ones(len(d)); same = np.zeros(len(d), int); opp = np.zeros(len(d), int); same_src = np.zeros(len(d), bool); opn = {}
        for k, r in enumerate(d.itertuples(index=False)):
            lst = [x for x in opn.get(r.coin, []) if x[0] > r.t_in]; opn[r.coin] = lst
            s_ = [x for x in lst if x[1] == r.side]; o_ = [x for x in lst if x[1] != r.side]
            same[k] = len(s_); opp[k] = len(o_); same_src[k] = any(x[2] == r.src for x in s_)
            if mode == "B" and s_: keep[k] = False
            if mode == "C" and s_: mult[k] = 0.5
            if mode == "D" and o_: keep[k] = False
            if mode == "E" and same_src[k]: keep[k] = False
            if keep[k]: lst.append((r.t_out, r.side, r.src))
        return keep, mult, same, opp, same_src
    _, _, sm, op, ss = tag(D4, "A"); D4["same"] = sm; D4["opp"] = op; D4["ss"] = ss
    y25 = pd.Timestamp("2025-01-01").timestamp()
    def grp(nm, q):
        q1, q2 = q[q.t_in < y25], q[q.t_in >= y25]
        pr(f"  {nm}: {len(q)} угод ({100 * len(q) / len(D4):.0f}%) · ${q.u.mean():+.2f}/угоду · у плюсі {100 * (q.u > 0).mean():.0f}% · 2024 ${q1.u.mean() if len(q1) else 0:+.2f} | 2025–26 ${q2.u.mean() if len(q2) else 0:+.2f} · разом ${q.u.sum():+,.0f}")
    grp("перша угода по монеті (нічого не відкрито)", D4[(D4.same == 0) & (D4.opp == 0)])
    grp("вже відкрита в той самий бік (будь-яка)", D4[D4.same > 0])
    grp("  …з тієї самої стратегії", D4[D4.ss])
    grp("  …лише з іншої стратегії", D4[(D4.same > 0) & ~D4.ss])
    grp("  …вже 2+ в той самий бік", D4[D4.same >= 2])
    grp("вже відкрита протилежна", D4[D4.opp > 0])
    pr("  за видами (друга в той самий бік): " + " · ".join(f"{k} {len(g)} ${g.u.mean():+.2f}" for k, g in D4[D4.same > 0].groupby("src")))
    for mode, nm in (("A", "A як зараз (крок 4)"), ("B", "B не брати, якщо по монеті вже відкрита в той самий бік"), ("C", "C такі другі — пів ризику"), ("D", "D не брати, якщо відкрита протилежна"), ("E", "E другі в той самий бік лише від іншої стратегії")):
        kp, ml, *_ = tag(D4, mode); d = D4[kp].copy(); d["u"] = d.u * ml[kp]
        show(nm, d[["src", "sym", "side", "t_in", "t_out", "u", "yr"]])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v56:", exc); traceback.print_exc()

# ---------- v57 ВЕЛИКА ПАЧКА ДИВЕРГЕНЦІЙ (18.12.2026, власниця: «так, запускай» — після 17 шортів на одній свічці, 7 стопів) — записано ДО запуску ----------
# База — крок 4 (v55). Пачка = скільки ДИВЕРГЕНЦІЙ на одній 4h-свічці входу. Варіанти: A як зараз (TOP $10 / решта $5); B пачка 10+ — усі по $5;
# C пачка 10+ — лише TOP; D пачка 8+ — усі по $5; E пачка 10+ — не більше 5 угод (спершу TOP). Критерій: падіння менше при прибутку ≥ 95% від A,
# або плюс і в 2024, і в 2025–26 краще за A. ГІПОТЕЗА.
pr("\n=== v57 ВЕЛИКА ПАЧКА ДИВЕРГЕНЦІЙ ===")
try:
    C7 = CVt.copy(); C7["wave"] = C7.groupby("t_in").sym.transform("size"); C7["top"] = C7.top.astype(bool)
    pr(f"  ДИВЕРГЕНЦІЙ {len(C7)}; у пачках 10+: {int((C7.wave >= 10).sum())} ({C7[C7.wave >= 10].t_in.nunique()} пачок), 8+: {int((C7.wave >= 8).sum())}")
    for lo, hi in ((1, 2), (2, 4), (4, 8), (8, 10), (10, 99)):
        q = C7[(C7.wave >= lo) & (C7.wave < hi)]
        if len(q): pr(f"    пачка {lo}–{hi - 1}: {len(q)} угод · ${q.u.mean():+.2f}/угоду · 2024 ${q[q.yr <= 2024].u.mean() if (q.yr <= 2024).any() else 0:+.2f} | 2025–26 ${q[q.yr > 2024].u.mean() if (q.yr > 2024).any() else 0:+.2f} · пачки: у мінусі {100 * (q.groupby('t_in').u.sum() < 0).mean():.0f}%, найгірша ${q.groupby('t_in').u.sum().min():+.0f}")
    base = pd.concat([B2, REt])
    def v(nm, c): show(nm, pd.concat([base, c[["src", "sym", "side", "t_in", "t_out", "u", "yr"]]]))
    v("A як зараз (крок 4)", C7)
    c = C7.copy(); m = (c.wave >= 10) & c.top; c.loc[m, "u"] = c.loc[m, "u"] / 2; v("B пачка 10+ — усі по $5", c)
    v("C пачка 10+ — лише TOP", C7[(C7.wave < 10) | C7.top])
    c = C7.copy(); m = (c.wave >= 8) & c.top; c.loc[m, "u"] = c.loc[m, "u"] / 2; v("D пачка 8+ — усі по $5", c)
    c = C7.sort_values(["t_in", "top"], ascending=[True, False]).copy(); c["rk"] = c.groupby("t_in").cumcount(); v("E пачка 10+ — не більше 5 (спершу TOP)", c[(c.wave < 10) | (c.rk < 5)])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v57:", exc); traceback.print_exc()

# ---------- v58 ДРУГА УГОДА НА ТУ САМУ МОНЕТУ В ТОЙ САМИЙ БІК — БІЛЬШИЙ РИЗИК (18.12.2026, згода власниці «так») — записано ДО запуску ----------
# Після v56: друга в той самий бік +$7,17 проти першої +$5,35. База — крок 4 (D4 з v56). F друга ×1,5 ($15 замість $10, $7,5 замість $5);
# G ×1,5 лише коли друга від ІНШОЇ стратегії; H ×1,5, але не коли по монеті відкрита й протилежна; K ×2 (довідка). Критерій: прибуток/падіння не гірше за A
# і прибуток більший у 2024 і в 2025–26. ГІПОТЕЗА.
pr("\n=== v58 ДРУГА УГОДА — РИЗИК ×1,5 ===")
try:
    def v58(nm, m, k):
        d = D4.copy(); d.loc[m, "u"] = d.loc[m, "u"] * k; show(nm, d[["src", "sym", "side", "t_in", "t_out", "u", "yr"]])
        u = d.groupby((d.t_out // 86400).astype(int)).u.sum(); eq = u.sort_index().cumsum().to_numpy(); dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()
        pr(f"      прибуток/падіння {u.sum() / abs(dd):.1f}")
    none = np.zeros(len(D4), bool); sm = (D4.same > 0).to_numpy()
    v58("A як зараз (крок 4)", none, 1.0)
    v58("F друга в той самий бік ×1,5", sm, 1.5)
    v58("G ×1,5 лише від іншої стратегії", sm & ~D4.ss.to_numpy(), 1.5)
    v58("H ×1,5, якщо немає відкритої протилежної", sm & (D4.opp == 0).to_numpy(), 1.5)
    v58("K друга ×2 (довідка)", sm, 2.0)
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v58:", exc); traceback.print_exc()

# ---------- v59 CVD НА МОМЕНТ ВХОДУ ДЛЯ ВСІХ СИГНАЛІВ (19.12.2026, власниця: «перевір ВІДСКОК з підтвердженням CVD і як би це допомогло з учорашніми стопами і з усіма сигналами») — записано ДО запуску ----------
# Події CVD на 4h (k=3, проміжок 5–60): бичача = нижче дно + вищий CVD АБО нижча вершина + вищий CVD (конвергенція); ведмежа = вища вершина + нижчий CVD.
# Час події — закриття бару підтвердження (b+3). Прапорці угоди: на монеті / на BTC, подія за останні 24 год (для ВІДСКОКУ — 48 год) до входу.
# Варіанти на $4000 (база — крок 4): B ВІДСКОК лише з бичачою подією (монета або BTC, 48 год); C SHORT не брати при бичачій події BTC (24 год);
# D SHORT по пів ризику при бичачій події BTC або монети (24 год); E LONG не брати при ведмежій події BTC (24 год); G лише ДИВЕРГЕНЦІЯ: не брати при бичачій BTC (24 год).
# Критерій — прибуток не менший і падіння менше, або краще і в 2024, і в 2025–26. ГІПОТЕЗА.
pr("\n=== v59 CVD НА МОМЕНТ ВХОДУ ===")
try:
    BULL, BEAR = {}, {}
    for s, a in HT.items():
        df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t")
        g = df.groupby(df.t // 14400 * 14400).agg(t=("t", "first"), h=("h", "max"), l=("l", "min"), v=("v", "sum"), tb=("tb", "sum")).reset_index(drop=True)
        t, h, l, v, tb = (g[k].to_numpy() for k in ("t", "h", "l", "v", "tb")); n = len(h); cv = np.cumsum(2 * tb - v)
        hp = [i for i in range(3, n - 3) if h[i] == h[i - 3:i + 4].max()]; lp = [i for i in range(3, n - 3) if l[i] == l[i - 3:i + 4].min()]
        bu, be = [], []
        for a_, b_ in zip(lp[:-1], lp[1:]):
            if 5 <= b_ - a_ <= 60 and l[b_] < l[a_] and cv[b_] > cv[a_]: bu.append(float(t[b_ + 3] + 14400) if b_ + 3 < n else np.inf)
        for a_, b_ in zip(hp[:-1], hp[1:]):
            if not 5 <= b_ - a_ <= 60 or b_ + 3 >= n: continue
            tc = float(t[b_ + 3] + 14400)
            if h[b_] < h[a_] and cv[b_] > cv[a_]: bu.append(tc)
            if h[b_] > h[a_] and cv[b_] < cv[a_]: be.append(tc)
        k_ = s.replace("USDT", "").upper(); BULL[k_] = np.sort(np.array(bu)); BEAR[k_] = np.sort(np.array(be))
    def has(arr, t0, w):
        if arr is None or not len(arr): return False
        j = np.searchsorted(arr, t0, side="right"); return j > 0 and arr[j - 1] > t0 - w
    D9 = D4.copy()
    D9["c_bull"] = [has(BULL.get(c), t, 86400) for c, t in zip(D9.coin, D9.t_in)]; D9["c_bear"] = [has(BEAR.get(c), t, 86400) for c, t in zip(D9.coin, D9.t_in)]
    D9["b_bull"] = [has(BULL.get("BTC"), t, 86400) for t in D9.t_in]; D9["b_bear"] = [has(BEAR.get("BTC"), t, 86400) for t in D9.t_in]
    D9["c_bull48"] = [has(BULL.get(c), t, 172800) for c, t in zip(D9.coin, D9.t_in)]; D9["b_bull48"] = [has(BULL.get("BTC"), t, 172800) for t in D9.t_in]
    pr(f"  угод {len(D9)}; з даними CVD по монеті: {int(D9.coin.isin(list(BULL)).sum())}")
    y25 = pd.Timestamp("2025-01-01").timestamp()
    def grp(nm, q):
        if len(q) < 15: pr(f"    {nm}: замало ({len(q)})"); return
        q1, q2 = q[q.t_in < y25], q[q.t_in >= y25]
        pr(f"    {nm}: {len(q)} · ${q.u.mean():+.2f}/угоду · у плюсі {100 * (q.u > 0).mean():.0f}% · 2024 ${q1.u.mean() if len(q1) else 0:+.2f} | 2025–26 ${q2.u.mean() if len(q2) else 0:+.2f}")
    for side, nm in ((-1, "SHORT"), (1, "LONG")):
        q = D9[D9.side == side]; pr(f"  {nm} (усі види):")
        grp("BTC: бичача подія CVD за 24 год", q[q.b_bull]); grp("BTC: ведмежа подія CVD за 24 год", q[q.b_bear]); grp("BTC: нічого", q[~q.b_bull & ~q.b_bear])
        grp("монета: бичача подія за 24 год", q[q.c_bull]); grp("монета: ведмежа подія за 24 год", q[q.c_bear]); grp("монета: нічого", q[~q.c_bull & ~q.c_bear])
    for src in ("ВІДСКОК", "ДИВЕРГЕНЦІЯ", "СВІНГ", "ІНТРАДЕЙ"):
        q = D9[D9.src == src]; pr(f"  {src}:")
        grp("бичача подія (монета або BTC) за 48 год", q[q.c_bull48 | q.b_bull48]); grp("без неї", q[~(q.c_bull48 | q.b_bull48)])
        grp("BTC бичача за 24 год", q[q.b_bull]); grp("BTC ведмежа за 24 год", q[q.b_bear])
    def v9(nm, d): show(nm, d[["src", "sym", "side", "t_in", "t_out", "u", "yr"]])
    v9("A як зараз (крок 4)", D9)
    v9("B ВІДСКОК лише з бичачою подією CVD (48 год)", D9[(D9.src != "ВІДСКОК") | D9.c_bull48 | D9.b_bull48])
    v9("C SHORT не брати при бичачій події BTC (24 год)", D9[~((D9.side < 0) & D9.b_bull)])
    d = D9.copy(); m = (d.side < 0) & (d.b_bull | d.c_bull); d.loc[m, "u"] = d.loc[m, "u"] / 2; v9("D SHORT пів ризику при бичачій BTC/монети (24 год)", d)
    v9("E LONG не брати при ведмежій події BTC (24 год)", D9[~((D9.side > 0) & D9.b_bear)])
    v9("G ДИВЕРГЕНЦІЯ не брати при бичачій події BTC (24 год)", D9[~((D9.src == "ДИВЕРГЕНЦІЯ") & D9.b_bull)])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v59:", exc); traceback.print_exc()

# ---------- v60 ТЕ САМЕ, ВІКНО 48 ГОДИН (19.12.2026, власниця: «перевір і 48 годин теж») — записано ДО запуску ----------
# Вчорашня пачка (18.12, 17 шортів ДИВЕРГЕНЦІЇ, 12 стопів): бичача дивергенція CVD на BTC підтвердилась 17.12 10:00 Київ — за 24–28 год до входів.
# Варіанти: C48 SHORT не брати при бичачій події BTC за 48 год; D48 SHORT пів ризику при бичачій BTC/монети за 48 год; G48 лише ДИВЕРГЕНЦІЯ не брати при бичачій BTC за 48 год;
# H48 те саме, що G48, але пів ризику. ГІПОТЕЗА.
pr("\n=== v60 CVD НА МОМЕНТ ВХОДУ — 48 ГОДИН ===")
try:
    for side, nm in ((-1, "SHORT"),):
        q = D9[D9.side == side]; pr(f"  {nm} (усі види):")
        grp("BTC: бичача подія CVD за 48 год", q[q.b_bull48]); grp("BTC: без неї", q[~q.b_bull48])
        grp("монета: бичача подія за 48 год", q[q.c_bull48]); grp("монета: без неї", q[~q.c_bull48])
    for src in ("ДИВЕРГЕНЦІЯ", "СВІНГ", "ІНТРАДЕЙ", "ПОВТОР ВХОДУ"):
        q = D9[(D9.src == src) & (D9.side < 0)]; pr(f"  {src} SHORT:"); grp("BTC бичача за 48 год", q[q.b_bull48]); grp("без неї", q[~q.b_bull48])
    v9("A як зараз (крок 4)", D9)
    v9("C48 SHORT не брати при бичачій події BTC (48 год)", D9[~((D9.side < 0) & D9.b_bull48)])
    d = D9.copy(); m = (d.side < 0) & (d.b_bull48 | d.c_bull48); d.loc[m, "u"] = d.loc[m, "u"] / 2; v9("D48 SHORT пів ризику при бичачій BTC/монети (48 год)", d)
    v9("G48 ДИВЕРГЕНЦІЯ не брати при бичачій події BTC (48 год)", D9[~((D9.src == "ДИВЕРГЕНЦІЯ") & D9.b_bull48)])
    d = D9.copy(); m = (d.src == "ДИВЕРГЕНЦІЯ") & d.b_bull48; d.loc[m, "u"] = d.loc[m, "u"] / 2; v9("H48 ДИВЕРГЕНЦІЯ пів ризику при бичачій події BTC (48 год)", d)
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v60:", exc); traceback.print_exc()

# ---------- v61 ДИВЕРГЕНЦІЇ RSI ЗА ТРЕНДОМ (SHORT) НА РАХУНКУ (22.12.2026, власниця: «так» після розбору Звірки №1, журнал GM) — записано ДО запуску ----------
# Правила — як у тихому журналі office_td/shadow_div.py: H4 з годинних, RSI14, пивот k=3, попередній сусідній пивот ≤ 60 барів; RS — вища вершина ціни, нижчий RSI;
# HS — нижча вершина ціни, вищий RSI; «за трендом» = ціна нижче MA200 → SHORT. Вхід — закриття бару підтвердження, стоп 2×ATR14, ціль 6R, ≤ 60 барів, стоп першим.
# Один відкритий запис на монету і вид. Наживо (Звірка): RS_T +$11,66 (27), HS_T +$4,78 (55). Варіанти на $4000 (база — крок 4): B + RS_T; C + HS_T; D + обидва;
# E + обидва по $5; F + обидва, але не коли по монеті вже відкрита ДИВЕРГЕНЦІЯ CVD (дубль). ГІПОТЕЗА.
pr("\n=== v61 ДИВЕРГЕНЦІЇ RSI ЗА ТРЕНДОМ ===")
try:
    def rsi_(x, n=14):
        d_ = np.diff(x, prepend=x[0]); up = pd.Series(np.maximum(d_, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.maximum(-d_, 0)).ewm(alpha=1 / n, adjust=False).mean()
        return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()
    drow = []
    for s, a in H1.items():
        if s in ("XAUUSDT", "XAGUSDT", "CLUSDT", "BZUSDT", "NATGASUSDT", "NVDAUSDT", "SPCXUSDT"): continue
        df = pd.DataFrame(a, columns=["t", "h", "l", "c"]).drop_duplicates("t")
        g = df.groupby(df.t // 14400 * 14400).agg(t=("t", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
        t, h, l, c = (g[k].to_numpy() for k in ("t", "h", "l", "c")); n = len(c)
        pc = np.r_[c[0], c[:-1]]; A = pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(14).mean().to_numpy(); m2 = pd.Series(c).rolling(200).mean().to_numpy(); R_ = rsi_(c)
        ext = pd.Series(h).rolling(7, center=True).max().to_numpy(); piv = [i for i in range(3, n - 3) if ext[i] == h[i]]
        busy = {"RS": -1, "HS": -1}
        for p, q in zip(piv[:-1], piv[1:]):
            i = q + 3
            if q - p > 60 or q - p < 4 or i + 61 >= n or not A[i] > 0 or np.isnan(m2[i]) or not R_[q] > 0 or not R_[p] > 0: continue
            kind = "RS" if (h[q] > h[p] and R_[q] < R_[p]) else ("HS" if (h[q] < h[p] and R_[q] > R_[p]) else None)
            if not kind or not c[i] < m2[i] or i <= busy[kind]: continue
            e = c[i]; rk = 2 * A[i]
            if not 0.0005 <= rk / e <= 0.25: continue
            r = None; j = i + 1
            while j <= i + 60:
                if h[j] >= e + rk: r = -1.0; break
                if l[j] <= e - 6 * rk: r = 6.0; break
                j += 1
            jj = min(j, i + 60)
            if r is None: r = (e - c[jj]) / rk
            busy[kind] = jj
            drow.append(dict(src="RSI_" + kind, sym=s, side=-1, t_in=float(t[i] + 14400), t_out=float(t[jj] + 14400), u=10 * (r - cost("sl" if r <= -1 else "tp", rk / e)), yr=int(pd.Timestamp(t[i], unit="s").year)))
    DR = pd.DataFrame(drow); lo_b, hi_b = int(B0.t_in.min() // 86400), int(B0.t_out.max() // 86400)
    DR = DR[(DR.t_in >= lo_b * 86400) & (DR.t_in <= hi_b * 86400)].copy(); DR["coin"] = DR.sym.str.replace("USDT", "", regex=False)
    y25 = pd.Timestamp("2025-01-01").timestamp()
    for k_ in ("RSI_RS", "RSI_HS"):
        q = DR[DR.src == k_]; q1, q2 = q[q.t_in < y25], q[q.t_in >= y25]
        pr(f"  {k_} окремо: {len(q)} угод ({len(q) / max(1, (hi_b - lo_b) / 30.4):.0f}/міс.) · ${q.u.mean():+.2f}/угоду · у плюсі {100 * (q.u > 0).mean():.0f}% · 2024 ${q1.u.mean():+.2f} | 2025–26 ${q2.u.mean():+.2f} · разом ${q.u.sum():+,.0f}")
    cvo = D4[D4.src == "ДИВЕРГЕНЦІЯ"][["coin", "t_in", "t_out"]]
    def dup(r):
        m = cvo[(cvo.coin == r.coin) & (cvo.t_in <= r.t_in) & (cvo.t_out > r.t_in)]; return len(m) > 0
    DR["dup"] = [dup(r) for r in DR.itertuples()]
    pr(f"  з них у той час уже відкрита ДИВЕРГЕНЦІЯ CVD на монеті: {int(DR.dup.sum())} ({100 * DR.dup.mean():.0f}%)")
    base = D4[["src", "sym", "side", "t_in", "t_out", "u", "yr"]]; cols = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]
    show("A як зараз (крок 4)", base)
    show("B + RSI звичайна ведмежа за трендом", pd.concat([base, DR[DR.src == "RSI_RS"][cols]]))
    show("C + RSI прихована ведмежа за трендом", pd.concat([base, DR[DR.src == "RSI_HS"][cols]]))
    show("D + обидві", pd.concat([base, DR[cols]]))
    h5 = DR[cols].copy(); h5["u"] = h5.u / 2; show("E + обидві по $5", pd.concat([base, h5]))
    show("F + обидві без дублів з ДИВЕРГЕНЦІЄЮ CVD", pd.concat([base, DR[~DR.dup][cols]]))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v61:", exc); traceback.print_exc()

pr("\n=== v62 СВІНГ-ПАЧКИ СР–ПТ, КОЛИ БІТКОЇН ПРОТИ НАС ===")
try:
    k_ = B1[sw].groupby(["t_in", "side"]).sym.transform("size").reindex(B1.index).fillna(0)
    m4 = (~badpack).to_numpy(); cols = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]
    S = B1[m4].copy(); S["k"] = k_.to_numpy()[m4]; S["wd"] = wd.to_numpy()[m4]; S["care"] = care.to_numpy()[m4]; S["sw"] = sw.to_numpy()[m4]; S["b24"] = b24v[m4]
    S = S[S.sw]; mid = S.wd.isin([2, 3, 4]); big = S.k >= 10
    def st(nm, g):
        if not len(g): pr(f"  {nm}: 0"); return
        pk = g.groupby(["t_in", "side"]).u.sum(); yr = g.groupby("yr").u.mean()
        pr(f"  {nm}: {len(g)} угод · пачок {len(pk)} · ${g.u.mean():+.2f}/угоду · у плюсі {100 * (g.u > 0).mean():.0f}% · разом ${g.u.sum():+,.0f} · по роках $/угоду " + " ".join(f"{y}:{v:+.2f}" for y, v in yr.items()) + f" · пачок у мінусі {100 * (pk < 0).mean():.0f}% · найгірша пачка ${pk.min():+,.0f} · найкраща ${pk.max():+,.0f}")
    st("пачка 10+ ср–пт, біткоїн ЗА нас", S[big & mid & ~S.care])
    st("пачка 10+ ср–пт, біткоїн ПРОТИ (ОБЕРЕЖНО)", S[big & mid & S.care])
    st("  з них SHORT", S[big & mid & S.care & (S.side < 0)])
    st("  з них LONG", S[big & mid & S.care & (S.side > 0)])
    ab = (S.b24 * S.side).abs() * 100
    for lo, hi in ((0, 1), (1, 2), (2, 4), (4, 99)): st(f"  біткоїн проти на {lo}–{hi}%", S[big & mid & S.care & (ab >= lo) & (ab < hi)])
    st("без пачки ср–пт, біткоїн ЗА нас", S[~big & mid & ~S.care])
    st("без пачки ср–пт, біткоїн ПРОТИ", S[~big & mid & S.care])
    key = set(zip(S[big & mid & S.care].sym, S[big & mid & S.care].t_in))
    base = D4[cols]; isk = np.array([(a, b) in key for a, b in zip(base.sym, base.t_in)])
    pr(f"  знайдено в кроці 4: {int(isk.sum())}")
    show("A як зараз (крок 4)", base)
    show("G без пачок ср–пт з біткоїном проти", base[~isk])
    h5 = base.copy(); h5.loc[isk, "u"] = h5.u[isk] / 2; show("H такі пачки по $5", h5)
    h15 = base.copy(); h15.loc[isk, "u"] = h15.u[isk] * 1.5; show("I такі пачки по $15", h15)
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v62:", exc); traceback.print_exc()

pr("\n=== v63 ДЗЕРКАЛЬНИЙ ПРОГНОЗ (аналоги в історії монети) ===")
try:
    L_, K_, HZ = 180, 5, (42, 180)
    def c4_(a):
        t, c = a[:, 0].astype(np.int64), a[:, 3]; m = ((t + 3600) % 14400) == 0
        return t[m] + 3600, np.log(c[m])
    cols = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]; base = D4[cols].copy()
    for h_ in HZ: base[f"f{h_}"] = np.nan; base[f"g{h_}"] = np.nan
    evs = []; t24 = pd.Timestamp("2024-01-01").timestamp()
    for s, a in H1.items():
        if s in ("XAUUSDT", "XAGUSDT", "CLUSDT", "BZUSDT", "NATGASUSDT", "NVDAUSDT", "SPCXUSDT"): continue
        t4, x = c4_(a); n = len(x)
        if n < L_ + 1500: continue
        W = np.lib.stride_tricks.sliding_window_view(x, L_); mu = W.mean(1, keepdims=True); sd = W.std(1, keepdims=True); sd[sd == 0] = np.nan
        Z = (W - mu) / sd; Z = np.nan_to_num(Z); ends = np.arange(L_ - 1, n)
        qi = list(range(L_ - 1 + 1500, n, 42))
        rows_ = base.index[base.sym == s]
        ti = np.searchsorted(t4, base.loc[rows_, "t_in"].to_numpy(), side="right") - 1
        qi = sorted(set(qi) | set(int(v) for v in ti if v >= L_ - 1 + 1500))
        if not qi: continue
        Q = Z[np.array(qi) - (L_ - 1)]; C = (Z @ Q.T) / L_
        res = {}
        for k, i in enumerate(qi):
            out = {}
            for h_ in HZ:
                ok = ends + h_ <= i
                cc = np.where(ok, C[:, k], -9); order = np.argsort(-cc)[:200]; pick = []
                for j in order:
                    if cc[j] < -1: break
                    if all(abs(j - p) >= 30 for p in pick): pick.append(j)
                    if len(pick) == K_: break
                if len(pick) < K_: out[h_] = (np.nan, np.nan); continue
                fut = np.array([x[ends[j] + h_] - x[ends[j]] for j in pick])
                out[h_] = (fut.mean(), max((fut > 0).sum(), (fut < 0).sum()))
            res[i] = out
            if t4[i] >= t24 and (i - (L_ - 1 + 1500)) % 42 == 0:
                for h_ in HZ:
                    if i + h_ < n and not np.isnan(out[h_][0]):
                        evs.append((s, h_, int(pd.Timestamp(t4[i], unit="s").year), out[h_][0], out[h_][1], x[i + h_] - x[i], x[i] - x[i - 180]))
        for r_, i in zip(rows_, ti):
            if int(i) in res:
                for h_ in HZ: base.at[r_, f"f{h_}"], base.at[r_, f"g{h_}"] = res[int(i)][h_]
    E = pd.DataFrame(evs, columns=["sym", "h", "yr", "fc", "agree", "act", "mom"])
    for h_ in HZ:
        e = E[(E.h == h_) & (E.act != 0)]
        hit = (np.sign(e.fc) == np.sign(e.act)); mh = (np.sign(e.mom) == np.sign(e.act)); up = (e.act > 0)
        pr(f"  перевірка 1, {h_ // 6} днів: прогнозів {len(e)} ({e.sym.nunique()} монет) · вгадав напрям {100 * hit.mean():.1f}% · імпульс 30 днів {100 * mh.mean():.1f}% · «завжди вгору» {100 * up.mean():.1f}% · " + " ".join(f"{y}:{100 * hit[e.yr == y].mean():.1f}%" for y in sorted(e.yr.unique())))
        s5 = e[e.agree == 5]; pr(f"     коли 5 з 5 згодні: {len(s5)} · вгадав {100 * (np.sign(s5.fc) == np.sign(s5.act)).mean():.1f}%")
    for h_ in HZ:
        b = base[base[f"f{h_}"].notna()]; ag = np.sign(b[f"f{h_}"]) * b.side > 0
        pr(f"  перевірка 2, {h_ // 6} днів: угод з прогнозом {len(b)} з {len(base)}")
        for nm, g in (("прогноз ЗА нас", b[ag]), ("прогноз ПРОТИ", b[~ag]), ("проти, 5 з 5", b[~ag & (b[f'g{h_}'] == 5)])):
            pr(f"     {nm}: {len(g)} · ${g.u.mean():+.2f}/угоду · у плюсі {100 * (g.u > 0).mean():.0f}% · " + " ".join(f"{y}:{v:+.2f}" for y, v in g.groupby('yr').u.mean().items()) + " · " + " ".join(f"{k}:{v:+.2f}({len(gg)})" for k, gg in g.groupby('src') for v in [gg.u.mean()] if len(gg) >= 30))
    a7 = (np.sign(base.f42) * base.side < 0) & base.f42.notna(); a30 = (np.sign(base.f180) * base.side < 0) & base.f180.notna(); a5 = a7 & (base.g42 == 5)
    show("A як зараз (крок 4)", base[cols])
    show("B не брати, коли прогноз 7 днів проти", base[~a7][cols])
    c5 = base[cols].copy(); c5.loc[a7, "u"] = c5.u[a7] / 2; show("C прогноз 7 днів проти — по $5", c5)
    show("D не брати, коли прогноз 30 днів проти", base[~a30][cols])
    show("E не брати, коли 5 з 5 проти (7 днів)", base[~a5][cols])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v63:", exc); traceback.print_exc()

pr("\n=== v64 ПРОГНОЗ + БІТКОЇН ЗА 3/7 ДНІВ ПО ВИДАХ ===")
try:
    bt_ = H1["BTCUSDT"]; bS = pd.Series(bt_[:, 3], index=bt_[:, 0].astype(np.int64))
    def bch(ts, hrs):
        k = int(ts // 3600 * 3600) - 3600; a_ = bS.get(k, np.nan); b_ = bS.get(k - hrs * 3600, np.nan); return a_ / b_ - 1
    G = base.copy(); G["b3"] = [bch(x, 72) for x in G.t_in]; G["b7"] = [bch(x, 168) for x in G.t_in]
    G["b3a"] = G.b3 * G.side < 0; G["b7a"] = G.b7 * G.side < 0; G["fa"] = (np.sign(G.f42) * G.side < 0) & G.f42.notna()
    G["per"] = np.where(G.yr <= 2024, "2024", "2025–26")
    def row(nm, g):
        if len(g) < 30: return
        p = g.groupby("per").u.mean()
        pr(f"     {nm}: {len(g)} · ${g.u.mean():+.2f} · " + " | ".join(f"{k}:{v:+.2f}" for k, v in p.items()))
    for src in ("ІНТРАДЕЙ", "СВІНГ", "ДИВЕРГЕНЦІЯ"):
        g = G[G.src == src]; pr(f"  {src}: {len(g)} угод, ${g.u.mean():+.2f}")
        for nm, m in (("BTC 3 дні ЗА", ~g.b3a), ("BTC 3 дні ПРОТИ", g.b3a), ("BTC 7 днів ЗА", ~g.b7a), ("BTC 7 днів ПРОТИ", g.b7a),
                      ("прогноз ЗА", ~g.fa), ("прогноз ПРОТИ", g.fa), ("BTC 3 дні ПРОТИ + прогноз ПРОТИ", g.b3a & g.fa), ("BTC 7 днів ПРОТИ + прогноз ПРОТИ", g.b7a & g.fa),
                      ("BTC 3 і 7 днів ПРОТИ", g.b3a & g.b7a), ("BTC 3 і 7 ПРОТИ + прогноз ПРОТИ", g.b3a & g.b7a & g.fa), ("SHORT, BTC 3 дні виріс > 3%", (g.side < 0) & (g.b3 > 0.03)), ("SHORT, BTC 7 днів виріс > 5%", (g.side < 0) & (g.b7 > 0.05))):
            row(nm, g[m])
    show("A як зараз (крок 4)", G[cols])
    for nm, m in (("B ІНТРАДЕЙ: не брати, коли BTC 3 дні проти", (G.src == "ІНТРАДЕЙ") & G.b3a),
                  ("C ІНТРАДЕЙ: не брати, коли BTC 3 і 7 днів проти", (G.src == "ІНТРАДЕЙ") & G.b3a & G.b7a),
                  ("D усі: не брати, коли BTC 3 і 7 днів проти + прогноз проти", G.b3a & G.b7a & G.fa),
                  ("E усі SHORT: не брати, коли BTC за 7 днів виріс > 5%", (G.side < 0) & (G.b7 > 0.05))):
        show(nm, G[~m][cols]); h5 = G[cols].copy(); h5.loc[m, "u"] = h5.u[m] / 2; show("   те саме по $5", h5)
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v64:", exc); traceback.print_exc()

pr("\n=== v65 ІНТРАДЕЙ «ПАЧКА» (PACK) ===")
try:
    P = TD[(TD.b24s > -2) & ((TD.hr >= 4) | (TD.btceth == 1))].copy()
    P["per"] = np.where(P.y <= 2024, "2024", "2025–26"); P["sz"] = np.where(P.btceth == 1, "з BTC і ETH", np.where(P.hr >= 10, "10+", np.where(P.hr >= 6, "6–9", "4–5")))
    def st(nm, g):
        if not len(g): pr(f"  {nm}: 0"); return
        pk = g.groupby([g.ts // 3600, g.side]).u.sum()
        pr(f"  {nm}: {len(g)} угод · пачок {len(pk)} · ${g.u.mean():+.2f}/угоду · у плюсі {100 * (g.u > 0).mean():.0f}% · " + " | ".join(f"{k}:{v:+.2f} ({(g.per == k).sum()})" for k, v in g.groupby('per').u.mean().items()) + " · по роках " + " ".join(f"{k}:{v:+.2f}" for k, v in g.groupby('y').u.mean().items()) + f" · пачок у мінусі {100 * (pk < 0).mean():.0f}% · найгірша ${pk.min():+,.0f} · найкраща ${pk.max():+,.0f}")
    st("усі пачки", P)
    for k in ("4–5", "6–9", "10+", "з BTC і ETH"): st(f"  {k}", P[P.sz == k])
    st("  LONG", P[P.side > 0]); st("  SHORT", P[P.side < 0])
    st("  без кишень", P[~P.pocket.astype(bool)])
    S_ = SENT.copy(); S_["per"] = np.where(S_.y <= 2024, "2024", "2025–26"); st("для порівняння: надіслані ІНТРАДЕЙ", S_)
    cols = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]; base = D4[cols]
    PP = pd.DataFrame({"src": "ІНТРАДЕЙ ПАЧКА", "sym": P.sym, "side": P.side, "t_in": P.ts, "t_out": P.ts + 48 * 3600, "u": P.u, "yr": P.y})
    lo_t = base.t_in.min(); PP = PP[PP.t_in >= lo_t]
    show("A як зараз (крок 4)", base)
    show("B + пачки ІНТРАДЕЙ по $10", pd.concat([base, PP]))
    p5 = PP.copy(); p5["u"] = p5.u / 2; show("C + пачки ІНТРАДЕЙ по $5", pd.concat([base, p5]))
    show("D + лише пачки 10+", pd.concat([base, PP[(P.loc[PP.index, "hr"] >= 10).to_numpy()]]))
    show("E + пачки без кишень по $10", pd.concat([base, PP[(~P.loc[PP.index, "pocket"].astype(bool)).to_numpy()]]))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v65:", exc); traceback.print_exc()

pr("\n=== v66 СВІНГ: BTC і ETH В РІЗНІ БОКИ ===")
try:
    Q = D4.sort_values("t_in", kind="stable").reset_index(drop=True).copy()
    Q["coin"] = Q.sym.astype(str).str.replace("USDT", "", regex=False).str.upper()
    isw = (Q.src == "СВІНГ").to_numpy(); co = Q.coin.to_numpy(); sd = Q.side.to_numpy(); ti = Q.t_in.to_numpy(float); to_ = Q.t_out.to_numpy(float)
    xo = np.zeros(len(Q), bool); bo = np.zeros(len(Q), bool); pair_u = np.full(len(Q), np.nan)
    swi = np.where(isw)[0]
    for k in swi:
        prev = swi[(ti[swi] < ti[k]) & (to_[swi] > ti[k])]
        if co[k] in ("BTC", "ETH"):
            oth = "ETH" if co[k] == "BTC" else "BTC"; m = prev[(co[prev] == oth) & (sd[prev] != sd[k])]
            if len(m): xo[k] = True; pair_u[k] = Q.u.iat[k] + Q.u.iloc[m].sum()
        if co[k] != "BTC":
            if len(prev[(co[prev] == "BTC") & (sd[prev] != sd[k])]): bo[k] = True
    Q["xo"] = xo; Q["bo"] = bo; Q["per"] = np.where(pd.to_datetime(Q.t_in, unit="s").dt.year <= 2024, "2024", "2025–26")
    def st(nm, g):
        if not len(g): pr(f"  {nm}: 0"); return
        pr(f"  {nm}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100 * (g.u > 0).mean():.0f}% · всього ${g.u.sum():+,.0f} · " + " | ".join(f"{k}:{v:+.2f} ({(g.per == k).sum()})" for k, v in g.groupby('per').u.mean().items()))
    S = Q[isw]; be = S[S.coin.isin(["BTC", "ETH"])]
    pr(f"  СВІНГ усього {len(S)}; по BTC {int((S.coin == 'BTC').sum())}, по ETH {int((S.coin == 'ETH').sum())}")
    st("BTC/ETH, коли інша з двох відкрита в протилежний бік", be[be.xo]); st("BTC/ETH, решта", be[~be.xo])
    pp = pair_u[~np.isnan(pair_u)]
    if len(pp): pr(f"  сума пари (нова + відкрита протилежна): {len(pp)} пар · ${pp.mean():+.2f} на пару · у плюсі {100 * (pp > 0).mean():.0f}%")
    for c in ("BTC", "ETH"):
        for s_, nm in ((1, "LONG"), (-1, "SHORT")): st(f"    {c} {nm} проти відкритої іншої", be[be.xo & (be.coin == c) & (be.side == s_)])
    st("СВІНГ (не BTC), відкритий проти відкритого СВІНГУ BTC", S[S.bo]); st("СВІНГ (не BTC), решта", S[(S.coin != "BTC") & ~S.bo])
    st("    з них LONG проти BTC SHORT", S[S.bo & (S.side > 0)]); st("    з них SHORT проти BTC LONG", S[S.bo & (S.side < 0)])
    c7 = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]; A_ = Q[c7]
    show("A як зараз (крок 4)", A_)
    show("B BTC/ETH проти відкритої іншої — не брати", Q[~Q.xo][c7])
    h = Q.copy(); h.loc[h.xo, "u"] = h.loc[h.xo, "u"] / 2; show("C BTC/ETH проти відкритої іншої — по $5", h[c7])
    show("D будь-який СВІНГ проти відкритого BTC — не брати", Q[~Q.bo][c7])
    h = Q.copy(); h.loc[h.bo, "u"] = h.loc[h.bo, "u"] / 2; show("E будь-який СВІНГ проти відкритого BTC — по $5", h[c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v66:", exc); traceback.print_exc()

pr("\n=== v67 ЛІМІТ РИЗИКУ В ОДИН БІК ===")
try:
    c7 = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]
    Z = D4[c7].sort_values("t_in", kind="stable").reset_index(drop=True).copy()
    def sim(cap=None, mode="skip"):
        keep = np.ones(len(Z), bool); mult = np.ones(len(Z)); opn = []; rk = np.zeros(len(Z))
        for k, (s_, a, b) in enumerate(zip(Z.side.to_numpy(), Z.t_in.to_numpy(float), Z.t_out.to_numpy(float))):
            opn = [x for x in opn if x[0] > a]; cur = sum(x[2] for x in opn if x[1] == s_); rk[k] = cur
            r = 10.0
            if cap is not None and cur + 10 > cap:
                if mode == "skip": keep[k] = False; continue
                r = 5.0; mult[k] = 0.5
            opn.append((b, s_, r))
        return keep, mult, rk
    _, _, rk = sim(); Z["rk"] = rk
    Z["per"] = np.where(pd.to_datetime(Z.t_in, unit="s").dt.year <= 2024, "2024", "2025–26")
    pr(f"  відкритий ризик в один бік у момент нової угоди: найбільше ${rk.max():,.0f} · середнє ${rk.mean():,.0f} · " + " · ".join(f">${c}: {100 * (rk >= c).mean():.1f}% угод" for c in (100, 200, 300, 400, 500)))
    for lo, hi in ((0, 100), (100, 200), (200, 300), (300, 400), (400, 10 ** 9)):
        g = Z[(Z.rk >= lo) & (Z.rk < hi)]
        if len(g): pr(f"    вже відкрито ${lo}–{hi if hi < 10 ** 9 else '…'}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · " + " | ".join(f"{k}:{v:+.2f} ({(g.per == k).sum()})" for k, v in g.groupby('per').u.mean().items()))
    show("A як зараз (крок 4)", Z[c7])
    for cap in (150, 200, 300, 400, 500):
        kp, _, _ = sim(cap, "skip"); show(f"ліміт ${cap} в один бік — понад не брати", Z[kp][c7])
        _, ml, _ = sim(cap, "half"); h = Z.copy(); h["u"] = h.u * ml; show(f"ліміт ${cap} в один бік — понад по $5", h[c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v67:", exc); traceback.print_exc()

pr("\n=== v68 ПРОБІЙНИЙ / ВІДБІЙНИЙ БАР З ДОВГОГО БОКОВИКА (журнал GY) ===")
try:
    FEE68 = 0.0015; BOX68 = 60; HMAX68 = 1.6
    def walk68(h, l, c, i, e, sl, tp, hold, sd):
        risk = sd * (e - sl)
        for j in range(i + 1, min(len(c), i + hold + 1)):
            if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, j
            if tp is not None and ((h[j] >= tp) if sd > 0 else (l[j] <= tp)): return sd * (tp - e) / risk, j
        j = min(len(c) - 1, i + hold); return sd * (c[j] - e) / risk, j
    TR68 = []; EV68 = []
    for s, a in H1.items():
        d_ = pd.DataFrame(a[:, :4], columns=["t", "h", "l", "c"]); d_["d"] = (d_.t // 86400).astype(int)
        g_ = d_.groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")); g_ = g_[g_.n >= 20]
        t = (g_.index.to_numpy() * 86400).astype(float); h, l, c = g_.h.to_numpy(), g_.l.to_numpy(), g_.c.to_numpy(); o = np.r_[c[0], c[:-1]]; n = len(c)
        if n < BOX68 + 30: continue
        rng = h - l; ar5 = pd.Series(rng).rolling(5).mean().shift(1).to_numpy()
        bhi = pd.Series(h).rolling(BOX68).max().shift(1).to_numpy(); blo = pd.Series(l).rolling(BOX68).min().shift(1).to_numpy()
        lo30 = pd.Series(c).rolling(30).min().to_numpy(); hi30 = pd.Series(c).rolling(30).max().to_numpy()
        for i in range(30, n):
            if c[i] >= 2 * lo30[i] and not c[i - 1] >= 2 * lo30[i - 1]: EV68.append((s, 1, t[i]))
            if c[i] <= 0.5 * hi30[i] and not c[i - 1] <= 0.5 * hi30[i - 1]: EV68.append((s, -1, t[i]))
        for sd in (1, -1):
            busy = -1
            for i in range(BOX68 + 5, n - 1):
                if i <= busy or not (bhi[i] > 0 and blo[i] > 0 and ar5[i] > 0): continue
                if not (bhi[i] / blo[i] <= HMAX68 and rng[i] >= 2 * ar5[i]): continue
                if not ((c[i] > bhi[i]) if sd > 0 else (c[i] < blo[i])): continue
                lvl = bhi[i] if sd > 0 else blo[i]
                ent = [("P пробійний бар", i, c[i], lvl, l[i] if sd > 0 else h[i])]
                for j in range(i + 1, min(n - 1, i + 11)):
                    touch = (l[j] <= lvl * 1.01) if sd > 0 else (h[j] >= lvl * 0.99)
                    ok = (c[j] > lvl and c[j] > o[j]) if sd > 0 else (c[j] < lvl and c[j] < o[j])
                    if touch and ok:
                        ex_ = lvl * (0.99 if sd > 0 else 1.01); ent.append(("R відбій від рівня (ретест)", j, c[j], ex_, min(l[j], ex_) if sd > 0 else max(h[j], ex_))); break
                    if sd * c[j] < sd * lvl - 0.03 * lvl: break
                far = h[i] if sd > 0 else l[i]; k0 = i + 2
                if k0 < n: far = max(far, h[i + 1]) if sd > 0 else min(far, l[i + 1])
                for j in range(k0 + 3, min(n - 1, k0 + 11)):
                    bh, bl = h[k0:j].max(), l[k0:j].min()
                    if (bl < lvl + 0.5 * (far - lvl)) if sd > 0 else (bh > lvl + 0.5 * (far - lvl)): break
                    if (c[j] > bh) if sd > 0 else (c[j] < bl): ent.append(("B база після руху", j, c[j], bl if sd > 0 else bh, bl if sd > 0 else bh)); break
                for nm, k, e, s1, s2 in ent:
                    for snm, sl0 in (("стоп за рівнем", s1), ("стоп за баром", s2)):
                        sl = sl0 * (1 - sd * 0.005); risk = sd * (e - sl)
                        if not risk > 0 or risk / e > 0.5: continue
                        rp = risk / e
                        for xn, tm, hold in (("3R", 3, 60), ("10R", 10, 120), ("тримати 60 днів", None, 60)):
                            R, jj = walk68(h, l, c, k, e, sl, None if tm is None else e + sd * tm * risk, hold, sd)
                            TR68.append(dict(src="ПРОБІЙ БОКОВИКА", sym=s, side=sd, kind=nm, stop=snm, ex=xn, t_in=t[k], t_out=t[jj], yr=pd.Timestamp(t[k], unit="s").year, u=10 * (R - FEE68 / rp), R=R, rp=rp))
                busy = i + 5
    T8 = pd.DataFrame(TR68); T8["per"] = np.where(T8.yr <= 2024, "2022–24", "2025–26")
    P8 = T8[(T8.kind.str.startswith("P")) & (T8.stop == "стоп за рівнем") & (T8.ex == "3R")]
    pr(f"  монет {len(H1)} · пробоїв боковика: LONG {int((P8.side > 0).sum())}, SHORT {int((P8.side < 0).sum())}")
    for (sd_, k, sn, xn), g in T8.groupby(["side", "kind", "stop", "ex"]):
        pr(f"  {'LONG' if sd_ > 0 else 'SHORT'} · {k} · {sn} · {xn}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100 * (g.u > 0).mean():.0f}% · стоп ~{100 * g.rp.mean():.0f}% · " + " | ".join(f"{p}:{v:+.2f} ({(g.per == p).sum()})" for p, v in g.groupby('per').u.mean().items()) + " · по роках " + " ".join(f"{y}:{v:+.2f}" for y, v in g.groupby('yr').u.mean().items()) + f" · найкраща {g.R.max():+.1f}R")
    for sd_ in (1, -1):
        ev = [x for x in EV68 if x[1] == sd_]; hit = sum(1 for s, _, te in ev if ((P8.sym == s) & (P8.side == sd_) & (P8.t_in <= te) & (P8.t_in >= te - 30 * 86400)).any())
        pr(f"  {'злетів ×2' if sd_ > 0 else 'обвалів ÷2'} за 30 днів: {len(ev)}; перед {hit} ({100 * hit / max(1, len(ev)):.0f}%) за 30 днів був наш пробійний бар")
    c7 = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]; A8 = D4[c7]; lo8 = A8.t_in.min()
    show("A як зараз (крок 4)", A8)
    best = []
    for (sd_, k, sn, xn), g in T8.groupby(["side", "kind", "stop", "ex"]):
        a24 = g[g.yr <= 2024].u.mean(); a26 = g[g.yr >= 2025].u.mean()
        if a24 > 0 and a26 > 0: best.append(((a24 + a26) / 2, sd_, k, sn, xn))
    pr(f"  варіантів у плюсі і в 2022–24, і в 2025–26: {len(best)}")
    for _, sd_, k, sn, xn in sorted(best, reverse=True)[:6]:
        g = T8[(T8.side == sd_) & (T8.kind == k) & (T8.stop == sn) & (T8.ex == xn) & (T8.t_in >= lo8)]
        show(f"A + {'LONG' if sd_ > 0 else 'SHORT'} {k} · {sn} · {xn}", pd.concat([A8, g[c7]]))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v68:", exc); traceback.print_exc()

pr("\n=== v69 ЯК ПРАЦЮЮТЬ БАРИ (журнал GZ, ЗОВНІШНЄ) ===")
try:
    FEE69 = 0.0015
    def bars69(a, sec):
        d_ = pd.DataFrame(a[:, :4], columns=["t", "h", "l", "c"]); d_["k"] = (d_.t // sec).astype(int)
        g_ = d_.groupby("k").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")); g_ = g_[g_.n >= max(1, int(0.8 * sec / 3600))]
        t = (g_.index.to_numpy() * sec).astype(float); h, l, c = g_.h.to_numpy(), g_.l.to_numpy(), g_.c.to_numpy(); return t, np.r_[c[0], c[:-1]], h, l, c
    def walk69(h, l, c, i, e, sl, tp, hold, sd):
        risk = sd * (e - sl)
        for j in range(i + 1, min(len(c), i + hold + 1)):
            if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, j
            if tp is not None and ((h[j] >= tp) if sd > 0 else (l[j] <= tp)): return sd * (tp - e) / risk, j
        j = min(len(c) - 1, i + hold); return sd * (c[j] - e) / risk, j
    R69 = []
    for tf, sec in (("1д", 86400), ("4г", 14400)):
        for s, a in H1.items():
            t, o, h, l, c = bars69(a, sec); n = len(c)
            if n < 60: continue
            rg_ = h - l; rg_[rg_ <= 0] = np.nan; body = c - o; up = c > o; dn = c < o
            ar20 = pd.Series(h - l).rolling(20).mean().shift(1).to_numpy()
            hi20 = pd.Series(h).rolling(20).max().shift(1).to_numpy(); lo20 = pd.Series(l).rolling(20).min().shift(1).to_numpy()
            mn7 = pd.Series(h - l).rolling(7).min().to_numpy()
            pos = (c - l) / rg_; lw = (np.minimum(o, c) - l) / rg_; uw = (h - np.maximum(o, c)) / rg_
            sig = {}
            sig[("пін-бар", 1)] = (lw >= 2 / 3) & (pos >= 2 / 3) & (l <= lo20)
            sig[("пін-бар", -1)] = (uw >= 2 / 3) & (pos <= 1 / 3) & (h >= hi20)
            pb = np.r_[np.nan, body[:-1]]; po = np.r_[np.nan, o[:-1]]; pc = np.r_[np.nan, c[:-1]]
            sig[("поглинання", 1)] = up & (pb < 0) & (c >= po) & (o <= pc) & (l <= lo20 * 1.01)
            sig[("поглинання", -1)] = dn & (pb > 0) & (c <= po) & (o >= pc) & (h >= hi20 * 0.99)
            ins = np.r_[False, (h[1:] <= h[:-1]) & (l[1:] >= l[:-1])]; insH = np.r_[np.nan, np.where(ins, h, np.nan)[:-1]]; insL = np.r_[np.nan, np.where(ins, l, np.nan)[:-1]]
            sig[("внутрішній бар → вихід", 1)] = c > insH; sig[("внутрішній бар → вихід", -1)] = c < insL
            nr = (h - l) <= mn7 + 1e-12; nrH = np.r_[np.nan, np.where(nr, h, np.nan)[:-1]]; nrL = np.r_[np.nan, np.where(nr, l, np.nan)[:-1]]
            sig[("NR7 → вихід", 1)] = c > nrH; sig[("NR7 → вихід", -1)] = c < nrL
            wrb = (h - l) >= 2 * ar20
            sig[("широкий бар → за ним", 1)] = wrb & (pos >= 0.75); sig[("широкий бар → за ним", -1)] = wrb & (pos <= 0.25)
            sig[("широкий бар → проти", 1)] = wrb & (pos <= 0.25); sig[("широкий бар → проти", -1)] = wrb & (pos >= 0.75)
            u3 = up & np.r_[False, up[:-1]] & np.r_[False, False, up[:-2]]; d3 = dn & np.r_[False, dn[:-1]] & np.r_[False, False, dn[:-2]]
            sig[("3 бари → далі", 1)] = u3; sig[("3 бари → далі", -1)] = d3; sig[("3 бари → проти", 1)] = d3; sig[("3 бари → проти", -1)] = u3
            rnd = np.zeros(n, bool); rnd[25::5] = True; sig[("випадковий вхід", 1)] = rnd; sig[("випадковий вхід", -1)] = rnd
            for (nm, sd), m in sig.items():
                m = np.nan_to_num(m.astype(float)) > 0; busy = -1
                for i in np.where(m)[0]:
                    if i < 25 or i >= n - 1 or i <= busy: continue
                    e = c[i]; ext = (l[i] if sd > 0 else h[i]) * (1 - sd * 0.002)
                    if nm.startswith(("внутрішній", "NR7")): ext = ((insL[i] if sd > 0 else insH[i]) if nm.startswith("внутр") else (nrL[i] if sd > 0 else nrH[i])) * (1 - sd * 0.002)
                    risk = sd * (e - ext)
                    if not risk > 0 or risk / e > 0.3 or risk / e < 0.002: continue
                    rp = risk / e; last = i
                    for xn, tm in (("2R", 2), ("3R", 3), ("10 барів", None)):
                        R, jj = walk69(h, l, c, i, e, ext, None if tm is None else e + sd * tm * risk, 10 if tm is None else 60, sd); last = max(last, jj)
                        R69.append((tf, nm, sd, xn, s, t[i], t[jj], pd.Timestamp(t[i], unit="s").year, 10 * (R - FEE69 / rp)))
                    if nm != "випадковий вхід": busy = i                          # один вхід на бар
    Q9 = pd.DataFrame(R69, columns=["tf", "nm", "side", "ex", "sym", "t_in", "t_out", "yr", "u"]); Q9["per"] = np.where(Q9.yr <= 2024, "2022–24", "2025–26")
    base9 = Q9[Q9.nm == "випадковий вхід"].groupby(["tf", "side", "ex"]).u.mean()
    good = []
    for (tf, nm, sd, xn), g in Q9.groupby(["tf", "nm", "side", "ex"]):
        a1 = g[g.per == "2022–24"].u.mean(); a2 = g[g.per == "2025–26"].u.mean(); b_ = base9.get((tf, sd, xn), np.nan)
        pr(f"  {tf} · {'LONG' if sd > 0 else 'SHORT'} · {nm} · {xn}: {len(g)} · ${g.u.mean():+.2f}/угоду (випадковий {b_:+.2f}) · у плюсі {100 * (g.u > 0).mean():.0f}% · 2022–24 {a1:+.2f} | 2025–26 {a2:+.2f} · по роках " + " ".join(f"{y}:{v:+.2f}" for y, v in g.groupby('yr').u.mean().items()))
        if nm != "випадковий вхід" and len(g) >= 100 and a1 > 0 and a2 > 0 and g.u.mean() > b_ + 0.5: good.append((g.u.mean(), tf, nm, sd, xn))
    pr(f"  стійких (плюс в обох періодах, ≥100 угод, краще за випадковий на $0,50+): {len(good)}")
    c7 = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]; A9 = D4[c7]; lo9 = A9.t_in.min(); show("A як зараз (крок 4)", A9)
    for _, tf, nm, sd, xn in sorted(good, reverse=True)[:8]:
        g = Q9[(Q9.tf == tf) & (Q9.nm == nm) & (Q9.side == sd) & (Q9.ex == xn) & (Q9.t_in >= lo9)].copy(); g["src"] = f"БАР {nm}"
        show(f"A + {tf} {'LONG' if sd > 0 else 'SHORT'} {nm} · {xn} ($10)", pd.concat([A9, g[c7]]))
        g2 = g.copy(); g2["u"] = g2.u / 2; show(f"A + {tf} {'LONG' if sd > 0 else 'SHORT'} {nm} · {xn} ($5)", pd.concat([A9, g2[c7]]))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v69:", exc); traceback.print_exc()

pr("\n=== v70 ІНТРАДЕЙ ПІСЛЯ СЕРІЇ СТОПІВ; ШОРТИ ПРИ BTC +0,5…2% (журнал HA) ===")
try:
    c7 = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]; A0 = D4[c7].copy()
    lo_d, hi_d = int(A0.t_in.min() // 86400), int(A0.t_out.max() // 86400)
    u_ = A0.groupby((A0.t_out // 86400).astype(int)).u.sum().reindex(range(lo_d, hi_d + 1), fill_value=0.0); eq = 4000 + u_.cumsum().to_numpy(); pk = np.maximum.accumulate(np.r_[4000, eq])[1:]
    dd = eq - pk; k_min = int(np.argmin(dd)); k_pk = int(np.where(eq[:k_min + 1] >= pk[k_min] - 1e-9)[0][-1]); rec = np.where(eq[k_min:] >= pk[k_min])[0]
    D_ = lambda k: pd.Timestamp((lo_d + k) * 86400, unit="s").date()
    pr(f"  найбільше падіння A: ${dd.min():,.0f} — від піку {D_(k_pk)} до дна {D_(k_min)} ({k_min - k_pk} днів), відновлення {D_(k_min + int(rec[0])) if len(rec) else 'ще ні'} ({int(rec[0]) if len(rec) else '—'} днів після дна)")
    day_ = u_.to_numpy(); pr(f"  найгірший день A: ${day_.min():+,.0f}; найгірший тиждень: ${pd.Series(day_).rolling(7).sum().min():+,.0f}; днів гірше −$100: {int((day_ < -100).sum())}")
    for p_ in (5, 10, 20): pr(f"    інших падінь понад ${p_ * 40}: " + str(int(((dd[1:] < -p_ * 40) & (dd[:-1] >= -p_ * 40)).sum())))
    X = SENT[~SENT.pocket.astype(bool)].copy(); X = X[X.ts >= A0.t_in.min()].sort_values("ts").reset_index(drop=True)
    X["t_out"] = X.ts + 48 * 3600; ti, to, uu = X.ts.to_numpy(float), X.t_out.to_numpy(float), X.u.to_numpy(float); order = np.argsort(to)
    stk = np.zeros(len(X), int)
    for i in range(len(X)):
        done = order[to[order] <= ti[i]]
        cnt = 0
        for j in done[::-1]:
            if uu[j] < 0: cnt += 1
            else: break
        stk[i] = cnt
    X["stk"] = stk; X["per"] = np.where(X.y <= 2024, "2024", "2025–26")
    pr(f"  ІНТРАДЕЙ у наборі: {len(X)} угод, ${X.u.mean():+.2f}/угоду, у плюсі {100 * (X.u > 0).mean():.0f}%; найдовша серія стопів (за закриттям) {int(stk.max())}")
    for lo_, hi_ in ((0, 1), (1, 3), (3, 5), (5, 8), (8, 999)):
        g = X[(X.stk >= lo_) & (X.stk < hi_)]
        if len(g): pr(f"    перед угодою {lo_}{'' if hi_ == lo_ + 1 else ('+' if hi_ > 100 else f'–{hi_ - 1}')} стопів поспіль: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100 * (g.u > 0).mean():.0f}% · " + " | ".join(f"{k}:{v:+.2f} ({(g.per == k).sum()})" for k, v in g.groupby('per').u.mean().items()))
    for nm, m in (("BTC за добу за нас", X.b24s > 0), ("BTC проти 0–0,5%", (X.b24s <= 0) & (X.b24s > -0.5)), ("BTC проти 0,5–2%", (X.b24s <= -0.5) & (X.b24s > -2))):
        for sd, sn in ((1, "LONG"), (-1, "SHORT")):
            g = X[m & (X.side == sd)]
            if len(g): pr(f"    {sn} · {nm}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100 * (g.u > 0).mean():.0f}% · " + " | ".join(f"{k}:{v:+.2f} ({(g.per == k).sum()})" for k, v in g.groupby('per').u.mean().items()))
    key = set(zip(X.sym, X.ts.astype(float))); A0["k_"] = list(zip(A0.sym, A0.t_in.astype(float)))
    td = (A0.src == "ІНТРАДЕЙ").to_numpy(); mp_stk = dict(zip(zip(X.sym, X.ts.astype(float)), X.stk)); mp_b = dict(zip(zip(X.sym, X.ts.astype(float)), X.b24s))
    A0["stk"] = [mp_stk.get(k, 0) if t else 0 for k, t in zip(A0.k_, td)]; A0["b24s"] = [mp_b.get(k, 0.0) if t else 0.0 for k, t in zip(A0.k_, td)]
    pr(f"  збіг ІНТРАДЕЮ набору з таблицею: {int(sum(1 for k, t in zip(A0.k_, td) if t and k in key))} з {int(td.sum())}")
    show("A як зараз (крок 4)", A0[c7])
    for k in (3, 5, 8):
        m = td & (A0.stk >= k).to_numpy()
        h = A0.copy(); h.loc[m, "u"] = h.loc[m, "u"] / 2; show(f"після {k}+ стопів поспіль ІНТРАДЕЙ по $5", h[c7])
        show(f"після {k}+ стопів поспіль ІНТРАДЕЙ не брати", A0[~m][c7])
    m = td & ((A0.b24s <= -0.5) & (A0.b24s > -2)).to_numpy()
    h = A0.copy(); h.loc[m, "u"] = h.loc[m, "u"] / 2; show("ІНТРАДЕЙ, BTC проти 0,5–2% — по $5", h[c7]); show("ІНТРАДЕЙ, BTC проти 0,5–2% — не брати", A0[~m][c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v70:", exc); traceback.print_exc()

pr("\n=== v71 ІНСТРУМЕНТИ SYNC & TRADE ЯК ФІЛЬТР НАШИХ СИГНАЛІВ: SuperTrend, тижневий VWAP (журнал HB; ЗОВНІШНЄ, ГІПОТЕЗА) ===")
# Власниця 31.12.2026: «знайди в мережі … прогнати на історії … чи допомогло б уникнути невірних сигналів і стопів». GEX — історії немає (лише тихий запис наживо).
# SuperTrend: ATR 10 (RMA), множник 3 — типові налаштування TradingView (ЗОВНІШНЄ). Тижневий VWAP: від понеділка 00:00 UTC, типова ціна (h+l+c)/3 × обсяг.
# «За нас»: LONG при SuperTrend угору / ціна вище VWAP; SHORT — навпаки. Лише закриті бари до входу. Набір — крок 4 (A), 2024–26.
try:
    c7 = ["src", "sym", "side", "t_in", "t_out", "u", "yr"]; A0 = D4[c7].copy().reset_index(drop=True)
    def _agg(a, P):
        df = pd.DataFrame(a[:, :4], columns=["t", "h", "l", "c"]); g = df.groupby(df.t // P * P).agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("t", "size"))
        g = g[g.n >= max(1, int(P // 3600) - 1)]; return g.index.to_numpy(float) + P, g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()
    def _st(h, l, c, per=10, m=3.0):
        n = len(c); pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); atr = pd.Series(tr).ewm(alpha=1 / per, adjust=False).mean().to_numpy()
        hl = (h + l) / 2; up = hl - m * atr; dn = hl + m * atr; fu = up.copy(); fd = dn.copy(); tr_ = np.ones(n, int)
        for i in range(1, n):
            fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]
            fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
            tr_[i] = 1 if c[i] > fd[i - 1] else (-1 if c[i] < fu[i - 1] else tr_[i - 1])
        tr_[:per] = 0; return tr_
    STD = {}
    for s_, a_ in H1.items():
        for P, nm in ((14400, "4h"), (86400, "1d")):
            te, h_, l_, c_ = _agg(a_, P); STD[(s_, nm)] = (te, _st(h_, l_, c_))
    def st_at(s_, nm, t):
        v = STD.get((s_, nm))
        if v is None: return 0
        k = np.searchsorted(v[0], t, side="right") - 1
        return int(v[1][k]) if k >= 0 else 0
    VW = {}
    try:
        for s_, a_ in HT.items():
            df = pd.DataFrame(a_, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t"); wk = ((df.t - 345600) // 604800).astype(np.int64)   # тиждень з понеділка 00:00 UTC
            pv = ((df.h + df.l + df.c) / 3 * df.v).groupby(wk).cumsum(); vv = df.v.groupby(wk).cumsum()
            VW[s_] = (df.t.to_numpy(float) + 3600, df.c.to_numpy(), (pv / vv.replace(0, np.nan)).to_numpy())
    except NameError:
        pr("  немає годинних обсягів (HT) — VWAP пропущено")
    def vw_at(s_, t):
        v = VW.get(s_)
        if v is None: return 0
        k = np.searchsorted(v[0], t, side="right") - 1
        if k < 0 or not np.isfinite(v[2][k]): return 0
        return 1 if v[1][k] > v[2][k] else -1
    sd = np.sign(A0.side.to_numpy(float)).astype(int); ti = A0.t_in.to_numpy(float); sy = A0.sym.astype(str).to_numpy()
    F = {}
    F["SuperTrend монети 4h"] = np.array([st_at(s_, "4h", t) for s_, t in zip(sy, ti)]) * sd
    F["SuperTrend монети 1d"] = np.array([st_at(s_, "1d", t) for s_, t in zip(sy, ti)]) * sd
    F["SuperTrend BTC 4h"] = np.array([st_at("BTCUSDT", "4h", t) for t in ti]) * sd
    F["SuperTrend BTC 1d"] = np.array([st_at("BTCUSDT", "1d", t) for t in ti]) * sd
    if VW:
        F["тижневий VWAP монети"] = np.array([vw_at(s_, t) for s_, t in zip(sy, ti)]) * sd
        F["тижневий VWAP BTC"] = np.array([vw_at("BTCUSDT", t) for t in ti]) * sd
        z = F["SuperTrend BTC 4h"]; w = F["тижневий VWAP монети"]
        F["разом: ST BTC 4h і VWAP монети"] = np.where((z > 0) & (w > 0), 1, np.where((z < 0) & (w < 0), -1, 0))
    per = np.where(A0.yr.to_numpy() <= 2024, "2024", "2025–26"); stop = A0.u.to_numpy() < -8
    pr(f"  угод у наборі A: {len(A0)}; стопів (≤ −$8): {int(stop.sum())}")
    def row(nm, m):
        g = A0[m]; p_ = per[m]
        if not len(g): return
        pr(f"    {nm}: {len(g)} угод · ${g.u.mean():+.2f}/угоду · у плюсі {100 * (g.u > 0).mean():.0f}% · стопів {100 * stop[m].mean():.0f}% · " + " | ".join(f"{k}:{g.u[p_ == k].mean():+.2f} ({(p_ == k).sum()})" for k in ("2024", "2025–26") if (p_ == k).any()))
    for nm, f in F.items():
        pr(f"  {nm}:")
        row("за нас", f > 0); row("проти", f < 0); row("немає даних", f == 0)
        for src in ("СВІНГ", "ІНТРАДЕЙ"):
            ms = (A0.src == src).to_numpy()
            if ms.any(): row(f"{src} за нас", ms & (f > 0)); row(f"{src} проти", ms & (f < 0))
        prot = int((f < 0).sum()); stp = int((stop & (f < 0)).sum())
        pr(f"    якби «проти» не брали: прибрали б {stp} стопів із {int(stop.sum())}, але й {prot - stp} інших угод (їхній результат ${A0.u[(f < 0) & ~stop].sum():+,.0f})")
    show("A як зараз (крок 4)", A0[c7])
    for nm, f in F.items():
        show(f"{nm}: «проти» не брати", A0[f >= 0][c7])
        h = A0.copy(); h.loc[f < 0, "u"] = h.loc[f < 0, "u"] / 2; show(f"{nm}: «проти» по $5", h[c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v71:", exc); traceback.print_exc()

pr("\n=== v72 ЛИШЕ ІНТРАДЕЙ ПРОТИ ТРЕНДУ БІТКОЇНА: $5 / НЕ БРАТИ (журнал HC; ЗОВНІШНЄ, ГІПОТЕЗА) ===")
# Власниця 31.12.2026 «Так перевір». Ознаки — з v71 (SuperTrend BTC 4h 10/3; тижневий VWAP BTC). Інші види сигналів не чіпаємо.
try:
    A1 = A0.copy(); td = (A1.src == "ІНТРАДЕЙ").to_numpy()
    st_b = F["SuperTrend BTC 4h"]; vw_b = F.get("тижневий VWAP BTC", np.zeros(len(A1), int))
    VAR = {"ST BTC 4h проти": st_b < 0, "VWAP BTC проти": vw_b < 0, "обидва проти": (st_b < 0) & (vw_b < 0), "хоч одне проти": (st_b < 0) | (vw_b < 0)}
    for nm, m in VAR.items():
        g = A1[td & m]; k = A1[td & ~m]
        if len(g):
            yy = g.yr.to_numpy()
            pr(f"  ІНТРАДЕЙ {nm}: {len(g)} угод · ${g.u.mean():+.2f}/угоду (решта ІНТРАДЕЮ {len(k)} · ${k.u.mean():+.2f}) · " + " ".join(f"{y}:{g.u[yy == y].mean():+.2f}({(yy == y).sum()})" for y in sorted(set(yy))))
    show("A як зараз (крок 4)", A1[c7])
    for nm, m in VAR.items():
        mm = td & m
        h = A1.copy(); h.loc[mm, "u"] = h.loc[mm, "u"] / 2; show(f"ІНТРАДЕЙ {nm} → $5", h[c7])
        show(f"ІНТРАДЕЙ {nm} → не брати", A1[~mm][c7])
    for nm, m in VAR.items():                                            # дзеркало: ІНТРАДЕЙ ЗА трендом ×1,5 (лише для порівняння)
        mm = td & ~m
        h = A1.copy(); h.loc[mm, "u"] = h.loc[mm, "u"] * 1.5; show(f"ІНТРАДЕЙ за трендом ({nm} — ні) → $15", h[c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v72:", exc); traceback.print_exc()

# v73
pr("\n=== v73 ІНТРАДЕЙ: стоп не ближче 0,8% / 1% від входу при тих самих $10 (журнал HI; рахунок $4000, крок 4) ===")
# Власниця 01.01.2027: «перевір на історії». Інші види сигналів не чіпаємо. Короткі стопи ≤0,3% зараз не надсилаються (TIGHT, 01.01.2027).
try:
    A1 = A0.copy(); td = (A1.src == "ІНТРАДЕЙ").to_numpy()
    K = TD.set_index(["sym", "ts"])[["u", "u08", "u10", "rp"]]; K = K[~K.index.duplicated()]
    j = K.reindex(list(zip(A1.sym[td], A1.t_in[td])))
    pr(f"  ІНТРАДЕЙ у кроці 4: {td.sum()} угод, знайдено в TD {j.u.notna().sum()}")
    k = np.where(j.u.abs().to_numpy() >= 1, A1.u[td].to_numpy() / j.u.to_numpy(), 1.0); k = np.clip(np.round(np.nan_to_num(k, nan=1.0) * 2) / 2, 0.5, 2.0)
    rp_ = j.rp.to_numpy()
    show("A як у кроці 4 (з короткими стопами)", A1[c7])
    tight = np.zeros(len(A1), bool); tight[np.nonzero(td)[0]] = np.nan_to_num(rp_, nan=1.0) <= 0.003
    show("B як зараз у боті (стоп ≤0,3% не надсилаємо)", A1[~tight][c7])
    for nm, col in (("C стоп не ближче 0,8%", "u08"), ("D стоп не ближче 1%", "u10")):
        h = A1.copy(); v = j[col].to_numpy(); ok = ~np.isnan(v); idx = np.nonzero(td)[0][ok]
        h.loc[idx, "u"] = k[ok] * v[ok]; show(nm, h[c7])
        g = h.iloc[np.nonzero(td)[0]]; yy = g.yr.to_numpy()
        pr(f"      ІНТРАДЕЙ окремо: ${g.u.sum():+.0f} (було ${A1.u[td].sum():+.0f}) · " + " ".join(f"{y}:{g.u[yy == y].sum():+.0f}/{A1.u[td][yy == y].sum():+.0f}" for y in sorted(set(yy))))
        for sd_, snm in ((1, "LONG"), (-1, "SHORT")):
            m = (g.side == sd_).to_numpy(); pr(f"      {snm}: ${g.u[m].sum():+.0f} (було ${A1.u[td][m].sum():+.0f})")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v73:", exc); traceback.print_exc()

# v74
pr("\n=== v74 ІНТРАДЕЙ У ПОНЕДІЛОК (Київ): не брати / $5 (журнал HJ; рахунок $4000, крок 4) ===")
# Власниця 01.01.2027: «шукай спосіб зменшити стопи — години, дні…». Локально: понеділок −$4,78/угоду, мінус у всіх 6 півріччях 2024–26, 11 з 12 монет, перестановка днів p≈0,5%.
try:
    A1 = A0.copy(); td = (A1.src == "ІНТРАДЕЙ").to_numpy()
    mon = td & (pd.to_datetime(A1.t_in, unit="s", utc=True).dt.tz_convert("Europe/Kyiv").dt.dayofweek == 0).to_numpy()
    g = A1[mon]; yy = g.yr.to_numpy()
    pr(f"  ІНТРАДЕЙ у понеділок: {mon.sum()} угод · ${g.u.mean():+.2f}/угоду · " + " ".join(f"{y}:{g.u[yy == y].mean():+.2f}({(yy == y).sum()})" for y in sorted(set(yy))))
    show("A як у кроці 4", A1[c7])
    show("B ІНТРАДЕЙ у понеділок не брати", A1[~mon][c7])
    h = A1.copy(); h.loc[mon, "u"] = h.loc[mon, "u"] / 2; show("C ІНТРАДЕЙ у понеділок $5", h[c7])
    for dw, nm in ((6, "неділю"), (1, "вівторок")):
        m2 = td & (pd.to_datetime(A1.t_in, unit="s", utc=True).dt.tz_convert("Europe/Kyiv").dt.dayofweek == dw).to_numpy()
        show(f"контроль: ІНТРАДЕЙ у {nm} не брати", A1[~m2][c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v74:", exc); traceback.print_exc()

# v75
pr("\n=== v75 ІНТРАДЕЙ: «імпульс» на вході — 0 з 4 умов → $5 / не брати (журнал HJ; межі з 2024, рахунок $4000, крок 4) ===")
# Локально (2 178 угод): межі з 2024 — за вчорашнім екстремумом > 0,115 ATR, ціна над EMA20 1h > 1,8%, RSI 1h > 67,3, BTC за 24 год > 2,33% у бік угоди.
# 0 умов: 2024 +2,84 | 2025 −2,03 | 2026 −1,70; 3–4 умови: +5…+15 у кожному році.
try:
    A1 = A0.copy(); td = (A1.src == "ІНТРАДЕЙ").to_numpy()
    K = TD.set_index(["sym", "ts"])[["beyond_y", "tr1h", "rsi1h", "b24s"]]; K = K[~K.index.duplicated()]
    j = K.reindex(list(zip(A1.sym[td], A1.t_in[td])))
    m = ((j.beyond_y > 0.115).astype(int) + (j.tr1h > 0.018).astype(int) + (j.rsi1h > 67.27).astype(int) + (j.b24s > 2.33).astype(int)).to_numpy()
    mm = np.zeros(len(A1), int) - 1; mm[np.nonzero(td)[0]] = m
    for k_ in range(5):
        g = A1[mm == k_]; yy = g.yr.to_numpy()
        pr(f"  ІНТРАДЕЙ, умов {k_}: {len(g)} угод · ${g.u.mean():+.2f} · " + " ".join(f"{y}:{g.u[yy == y].mean():+.2f}({(yy == y).sum()})" for y in sorted(set(yy))))
    z = mm == 0
    show("A як у кроці 4", A1[c7])
    show("B ІНТРАДЕЙ з 0 умов не брати", A1[~z][c7])
    h = A1.copy(); h.loc[z, "u"] = h.loc[z, "u"] / 2; show("C ІНТРАДЕЙ з 0 умов $5", h[c7])
    h = A1.copy(); h.loc[mm >= 3, "u"] = h.loc[mm >= 3, "u"] * 1.5; show("D ІНТРАДЕЙ з 3–4 умовами $15", h[c7])
    h.loc[z, "u"] = h.loc[z, "u"] / 2; show("E C + D разом", h[c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v75:", exc); traceback.print_exc()

# v76
pr("\n=== v76 ІНТРАДЕЙ: стоп над вершиною (під дном) дивергенції CVD 1h перед сигналом, ризик $10 (журнал HK; рахунок $4000, крок 4) ===")
# Власниця 01.01.2027 «Так, перевір на історії» (приклад BTC №198: ведмежа CVD ~11:00, стоп 49 261 зачепило, ціна пішла до 47 570).
# Правило записане ДО запуску: дивергенція як у v53 (вершини/дна k=3, проміжок 5–60 барів 1h, CVD з taker_buy), друга вершина за ≤48 год до сигналу і підтверджена (3 бари) до нього,
# у бік угоди (SHORT — ціна вища вершина, CVD нижча; LONG — ціна нижче дно, CVD вище). Новий стоп = вершина ×1,001 (дно ×0,999), якщо він далі за теперішній; ціль та сама; обсяг під $10.
try:
    A1 = A0.copy(); td = (A1.src == "ІНТРАДЕЙ").to_numpy()
    SG = TDS.set_index(["sym", "ts"]); SG = SG[~SG.index.duplicated()]
    C15 = {}
    for s_ in set(A1.sym[td]):
        d_ = pd.read_csv(f"{CD15}/{s_}/15m.csv").drop_duplicates("open_time").sort_values("open_time")
        C15[s_] = (d_.open_time.to_numpy(float), d_.high.to_numpy(float), d_.low.to_numpy(float), d_.close.to_numpy(float))
    PV = {}
    for s_, a_ in HT.items():
        if s_ not in C15: continue
        df = pd.DataFrame(a_, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t"); t1, h1, l1, v1, tb1 = (df[k].to_numpy() for k in ("t", "h", "l", "v", "tb")); cv = np.cumsum(2 * tb1 - v1); n1 = len(t1)
        hp = [i for i in range(3, n1 - 3) if h1[i] == h1[i - 3:i + 4].max()]; lp = [i for i in range(3, n1 - 3) if l1[i] == l1[i - 3:i + 4].min()]
        bear = [(t1[b] + 4 * 3600, h1[b]) for a, b in zip(hp[:-1], hp[1:]) if 5 <= b - a <= 60 and h1[b] > h1[a] and cv[b] < cv[a]]
        bull = [(t1[b] + 4 * 3600, l1[b]) for a, b in zip(lp[:-1], lp[1:]) if 5 <= b - a <= 60 and l1[b] < l1[a] and cv[b] > cv[a]]
        PV[s_] = (np.array(bear) if bear else np.zeros((0, 2)), np.array(bull) if bull else np.zeros((0, 2)))
    newu = {}; info = []
    for ix in np.nonzero(td)[0]:
        s_, ts_, sd = A1.sym.iat[ix], float(A1.t_in.iat[ix]), int(A1.side.iat[ix])
        if (s_, ts_) not in SG.index or s_ not in PV: continue
        q = SG.loc[(s_, ts_)]; ev = PV[s_][0] if sd < 0 else PV[s_][1]
        ok = ev[(ev[:, 0] <= ts_) & (ev[:, 0] >= ts_ - 48 * 3600)] if len(ev) else ev
        if not len(ok): continue
        ext = ok[-1, 1] * (1.001 if sd < 0 else 0.999); e = float(q.e); d0 = abs(e - float(q.sl)); d1 = sd * (e - ext)
        if not d1 > d0: info.append((ix, 0)); continue
        t, h, l, c = C15[s_]; i = int(np.searchsorted(t, ts_))
        if i >= len(t) - 2: continue
        R, how = walk(h, l, c, i, 192, sd, e, e - sd * d1, float(q.tp)); newu[ix] = (10 * (R - cost(how, d1 / e)), d1 / e, d0 / e); info.append((ix, 1))
    ks = np.array(list(newu.keys()), int)
    pr(f"  ІНТРАДЕЙ у кроці 4: {td.sum()} угод; з дивергенцією CVD у бік угоди за 48 год: {len(info)}; з них стоп став далі: {len(ks)}")
    if len(ks):
        old = A1.u.to_numpy()[ks]; k_ = np.where(np.abs(old) >= 1, 1.0, 1.0); nu = np.array([newu[x][0] for x in ks]); yy = A1.yr.to_numpy()[ks]
        pr(f"    ці угоди: було ${old.sum():+.0f} (${old.mean():+.2f}) → стане ${nu.sum():+.0f} (${nu.mean():+.2f}) · стоп медіана {100*np.median([newu[x][2] for x in ks]):.2f}% → {100*np.median([newu[x][1] for x in ks]):.2f}% · стопів було {(old <= -9).mean():.0%} → {(nu <= -9).mean():.0%}")
        pr("    по роках (було/стане): " + " ".join(f"{y}:{old[yy == y].sum():+.0f}/{nu[yy == y].sum():+.0f}" for y in sorted(set(yy))))
        rpx = np.array([abs(float(SG.loc[(A1.sym.iat[ix], float(A1.t_in.iat[ix]))].e) - float(SG.loc[(A1.sym.iat[ix], float(A1.t_in.iat[ix]))].sl)) / float(SG.loc[(A1.sym.iat[ix], float(A1.t_in.iat[ix]))].e) if (A1.sym.iat[ix], float(A1.t_in.iat[ix])) in SG.index else 1.0 for ix in range(len(A1))])
        tight = td & (rpx <= 0.003)
        show("A як у кроці 4", A1[c7]); show("B як зараз у боті (стоп ≤0,3% не надсилаємо)", A1[~tight][c7])
        h = A1.copy(); h.loc[ks, "u"] = nu; show("C стоп над дивергенцією CVD (короткі стопи теж надсилаємо)", h[c7]); show("C2 те саме + стоп ≤0,3% не надсилаємо, якщо дивергенції немає", h[~(tight & ~np.isin(np.arange(len(A1)), ks))][c7])
        cap = np.array([newu[x][1] <= 0.02 for x in ks]); h = A1.copy(); h.loc[ks[cap], "u"] = nu[cap]; show("D те саме, лише якщо новий стоп ≤2%", h[c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v76:", exc); traceback.print_exc()

# v77
pr("\n=== v77 ІНТРАДЕЙ: «хто тисне» — купівлі ринком за останню 1h проти угоди → $5 / не брати (журнал HL; рахунок $4000, крок 4) ===")
# Журнал CS (01.12.2026): «тиснуть проти нас» +$0,35 проти +$1,29, гірше в кожному році; на рахунку не перевіряли. Живі записи TD до 01.01.2027: TP1 11% (проти) vs 19% (за).
# Правило ДО запуску: остання закрита 1h-свічка перед сигналом, частка купівель ринком tb/v; для LONG «проти» = < 0,5, для SHORT = > 0,5.
try:
    A1 = A0.copy(); td = (A1.src == "ІНТРАДЕЙ").to_numpy(); pr_ = np.full(len(A1), np.nan)
    HTi = {s_: (a_[:, 0], a_[:, 5], a_[:, 6]) for s_, a_ in HT.items()}
    for ix in np.nonzero(td)[0]:
        s_ = A1.sym.iat[ix]
        if s_ not in HTi: continue
        t1, v1, tb1 = HTi[s_]; k = int(np.searchsorted(t1, float(A1.t_in.iat[ix]) - 3600, side="right")) - 1
        if k < 0 or v1[k] <= 0 or float(A1.t_in.iat[ix]) - t1[k] > 7200: continue
        pr_[ix] = int(A1.side.iat[ix]) * (2 * tb1[k] / v1[k] - 1)
    ag = td & (pr_ < 0); fo = td & (pr_ >= 0)
    for nm, m in (("тиснуть ЗА нас", fo), ("тиснуть ПРОТИ нас", ag), ("немає даних", td & np.isnan(pr_))):
        g = A1[m]; yy = g.yr.to_numpy()
        pr(f"  ІНТРАДЕЙ, {nm}: {len(g)} угод · ${g.u.mean() if len(g) else 0:+.2f} · стопів {(g.u <= -9).mean() if len(g) else 0:.0%} · " + " ".join(f"{y}:{g.u[yy == y].mean():+.2f}({(yy == y).sum()})" for y in sorted(set(yy))))
    show("A як у кроці 4", A1[c7])
    show("B ІНТРАДЕЙ «тиснуть проти» не брати", A1[~ag][c7])
    h = A1.copy(); h.loc[ag, "u"] = h.loc[ag, "u"] / 2; show("C ІНТРАДЕЙ «тиснуть проти» $5", h[c7])
    st = td & (pr_ < -0.1); show("D не брати, лише коли тиснуть проти сильно (частка < 0,45 / > 0,55)", A1[~st][c7])
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v77:", exc); traceback.print_exc()
