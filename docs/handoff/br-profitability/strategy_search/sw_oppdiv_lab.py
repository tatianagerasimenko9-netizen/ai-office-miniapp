"""Чому СВІНГ SHORT XAG/XAU 16.12 пішли в стоп: вхід саме на бичачій дивергенції CVD біля вчорашнього мінімуму. Перевірка фільтрів на історії СВІНГу (42 монети, 2022–26). ГІПОТЕЗА.
Ознаки на момент входу (te = ts + 4 год): (1) протилежна дивергенція CVD на 1h за останні 24 год; (2) те саме на 4h за 48 год; (3) SHORT: ціна вже біля/нижче вчорашнього мінімуму (≤1 ATR 4h), LONG — дзеркально."""
import io, zipfile, urllib.request, datetime as dt, numpy as np, pandas as pd, sys, pickle, os
from concurrent.futures import ThreadPoolExecutor
SW = pd.read_csv(sys.argv[1]); PK = sys.argv[2]; U = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/futures/um/monthly/klines"
H = pickle.load(open(PK, "rb")) if os.path.exists(PK) else {}
have = {k[0] + "USDT" for k in H if k[1] == "1h"}; need = sorted(set(SW.sym) - have)
def job(a):
    s, ym = a
    try: r = urllib.request.urlopen(f"{U}/{s}/1h/{s}-1h-{ym}.zip", timeout=60).read()
    except Exception: return s, []
    out = []
    for ln in zipfile.ZipFile(io.BytesIO(r)).read(f"{s}-1h-{ym}.csv").decode().splitlines():
        p = ln.split(",")
        try: out.append((int(p[0]) // 1000, float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[5]), float(p[9])))
        except Exception: pass
    return s, out
J = []; d = dt.date(2021, 12, 1)
while d <= dt.date(2026, 11, 1): J += [(s, f"{d:%Y-%m}") for s in need]; d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
if J:
    with ThreadPoolExecutor(48) as ex:
        for s, r in ex.map(job, J):
            if r: H.setdefault((s.replace("USDT", ""), "1h"), []).extend(r)
    H = {k: (np.array(sorted(set(map(tuple, v)))) if isinstance(v, list) else v) for k, v in H.items()}; pickle.dump(H, open(PK, "wb"))
print("монет з даними", sum(1 for k in H if k[1] == "1h"), flush=True)
def divs(t, h, l, cv, K=3):
    """час підтвердження (bar b+K) бичачих і ведмежих дивергенцій CVD"""
    n = len(h); bull, bear = [], []
    lp = [i for i in range(K, n - K) if l[i] == l[i - K:i + K + 1].min()]; hp = [i for i in range(K, n - K) if h[i] == h[i - K:i + K + 1].max()]
    for a, b in zip(lp[:-1], lp[1:]):
        if 5 <= b - a <= 60 and l[b] < l[a] and cv[b] > cv[a]: bull.append(t[b + K] + (t[1] - t[0]))
    for a, b in zip(hp[:-1], hp[1:]):
        if 5 <= b - a <= 60 and h[b] > h[a] and cv[b] < cv[a]: bear.append(t[b + K] + (t[1] - t[0]))
    return np.array(bull), np.array(bear)
F = {}
for (s, tf), a in H.items():
    if tf != "1h": continue
    df = pd.DataFrame(a, columns=["t", "o", "h", "l", "c", "v", "tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    t, h, l, c, v, tb = (df[x].to_numpy() for x in ("t", "h", "l", "c", "v", "tb")); cv = np.cumsum(2 * tb - v)
    b1, s1 = divs(t, h, l, cv)
    g = df.groupby(df.t // 14400 * 14400).agg(t=("t", "first"), h=("h", "max"), l=("l", "min"), v=("v", "sum"), tb=("tb", "sum")).reset_index(drop=True)
    b4, s4 = divs(g.t.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), np.cumsum(2 * g.tb.to_numpy() - g.v.to_numpy()))
    day = (t // 86400).astype(int); dd = pd.DataFrame({"d": day, "h": h, "l": l}).groupby("d").agg(h=("h", "max"), l=("l", "min"))
    F[s + "USDT"] = dict(t=t, c=c, b1=b1, s1=s1, b4=b4, s4=s4, dd=dd)
rows = []
for r in SW.itertuples():
    f = F.get(r.sym)
    if f is None: continue
    te = r.ts + 14400; i = np.searchsorted(f["t"], te) - 1
    if i < 0: continue
    e = f["c"][i]; dday = int(te // 86400) - 1
    if dday not in f["dd"].index: continue
    yh, yl = f["dd"].loc[dday, "h"], f["dd"].loc[dday, "l"]; atr4 = r.atr_pct * e
    opp1 = (f["b1"] if r.side < 0 else f["s1"]); opp4 = (f["b4"] if r.side < 0 else f["s4"])
    o1 = bool(np.any((opp1 <= te) & (opp1 > te - 24 * 3600))); o4 = bool(np.any((opp4 <= te) & (opp4 > te - 48 * 3600)))
    near = (e - yl) / atr4 <= 1.0 if r.side < 0 else (yh - e) / atr4 <= 1.0
    rows.append(dict(sym=r.sym, side=r.side, yr=r.y, usd=r.usd, o1=o1, o4=o4, near=near))
X = pd.DataFrame(rows); X["per"] = np.where(X.yr <= 2024, "22–24", "25–26")
print("угод СВІНГу з даними", len(X), f"на угоду ${X.usd.mean():+.2f}")
def show(nm, m):
    q = X[m]; a = q[q.per == "22–24"].usd; b = q[q.per == "25–26"].usd
    print(f"  {nm:62} n={len(q):5} ${q.usd.mean():+.2f} стоп/мінус {100*(q.usd<0).mean():.0f}% | 22–24 ${a.mean():+.2f} ({len(a)}) | 25–26 ${b.mean():+.2f} ({len(b)}) | сума ${q.usd.sum():+,.0f}")
for sd, nm in ((-1, "SHORT"), (1, "LONG")):
    print(f"\n== СВІНГ {nm} ==")
    S_ = X.side == sd
    show("усі", S_)
    show("протилежна дивергенція CVD 1h за 24 год", S_ & X.o1); show("   без неї", S_ & ~X.o1)
    show("протилежна дивергенція CVD 4h за 48 год", S_ & X.o4); show("   без неї", S_ & ~X.o4)
    show("ціна вже біля вчорашнього " + ("мінімуму" if sd < 0 else "максимуму") + " (≤1 ATR)", S_ & X.near); show("   далі від нього", S_ & ~X.near)
    show("біля рівня І протилежна дивергенція 1h", S_ & X.near & X.o1); show("   решта", S_ & ~(X.near & X.o1))
