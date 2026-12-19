"""Кращий вхід і коротший стоп для СВІНГу і 💠 ДИВЕРГЕНЦІЇ (питання власниці 18.12.2026). Записано ДО запуску. ГІПОТЕЗА.
Тейк — та сама ціна, що на картці; ризик $10; пропущений вхід = $0; комісія 0,10% (СВІНГ) / 0,25% (ДИВЕРГЕНЦІЯ, як у cv-лабах) від ціни, у R.
Стопи: S0 як зараз; S1 за вчорашнім (UTC) максимумом/мінімумом +0,25 ATR; S2 за найближчою вершиною/дном (k=3, 1h, за 48 год) +0,25 ATR;
S3 (лише ДИВЕРГЕНЦІЯ) за вершиною дивергенції +0,25 ATR. Кожен — лише якщо ближчий за S0 (інакше S0).
Входи: E1 лімітний на пів дороги до S2 (24 год, далі пропуск) зі стопом S2; E2 після сигналу чекати 1h-дивергенцію CVD у бік угоди (24 год), вхід на її підтвердженні, стоп за її вершиною/дном +0,25 ATR."""
import pickle, numpy as np, pandas as pd, sys
H = pickle.load(open(sys.argv[1], "rb")); SW = pd.read_csv(sys.argv[2])
D = {}
for (s, tf), a in H.items():
    if tf != "1h": continue
    d = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    t = d.t.to_numpy().astype(np.int64); h, l, c, o, v, tb = (d[k].to_numpy() for k in ("h","l","c","o","v","tb"))
    g = d.groupby(d.t // 14400 * 14400).agg(t=("t","first"), h=("h","max"), l=("l","min"), c=("c","last"))
    pc = np.r_[g.c.iloc[0], g.c.to_numpy()[:-1]]; A4 = pd.Series(np.maximum(g.h - g.l, np.maximum(abs(g.h - pc), abs(g.l - pc)))).rolling(14).mean().to_numpy()
    a4 = pd.Series(A4, index=g.t.to_numpy().astype(np.int64))
    dh = d.groupby(d.t // 86400).h.max(); dl = d.groupby(d.t // 86400).l.min()
    cv = np.cumsum(2 * np.nan_to_num(tb) - v)
    ph = np.zeros(len(h), bool); pl = np.zeros(len(h), bool)
    for i in range(3, len(h) - 3): ph[i] = h[i] == h[i-3:i+4].max(); pl[i] = l[i] == l[i-3:i+4].min()
    D[s + "USDT" if not s.endswith("USDT") else s] = dict(t=t, h=h, l=l, c=c, o=o, cv=cv, a4=a4, dh=dh, dl=dl, ph=np.where(ph)[0], pl=np.where(pl)[0])
def sim(X, k0, sd, e, sl, tp, nb):
    h, l, c = X["h"], X["l"], X["c"]; n = len(c)
    for j in range(k0, min(n, k0 + nb)):
        if (h[j] >= sl) if sd < 0 else (l[j] <= sl): return -1.0, j
        if (l[j] <= tp) if sd < 0 else (h[j] >= tp): return abs(tp - e) / abs(sl - e), j
    j = min(n - 1, k0 + nb - 1); return sd * (c[j] - e) / abs(sl - e), j
def run(rows_in, fee, nb, has_div):
    out = []
    for r in rows_in:
        X = D.get(r["sym"]); 
        if X is None: continue
        t = X["t"]; k0 = int(np.searchsorted(t, r["ts"]))
        if k0 < 60 or k0 + nb >= len(t): continue
        sd = r["side"]; e = X["o"][k0]; s0 = r["s0"](e); tp = e + sd * r["tpR"] * abs(s0 - e)
        A = X["a4"].asof(int(r["ts"]) - 1); 
        if not A > 0: continue
        def closer(s): return s if (s - e) * sd < 0 and abs(s - e) < abs(s0 - e) and abs(s - e) / e > 0.002 else s0
        day = int(r["ts"] // 86400) - 1
        s1 = closer((X["dh"].get(day, np.nan) + 0.25 * A) if sd < 0 else (X["dl"].get(day, np.nan) - 0.25 * A))
        P = X["ph"] if sd < 0 else X["pl"]; P = P[(P < k0 - 3) & (P >= k0 - 48)]
        ext = [X["h"][p] for p in P if X["h"][p] > e] if sd < 0 else [X["l"][p] for p in P if X["l"][p] < e]
        s2 = closer((min(ext) + 0.25 * A) if sd < 0 else (max(ext) - 0.25 * A)) if ext else s0
        res = {}
        for nm, s in (("S0", s0), ("S1", s1), ("S2", s2)) + ((("S3", closer(r["peak"] + 0.25 * A)),) if has_div else ()):
            R, _ = sim(X, k0, sd, e, s, tp, nb); res[nm] = 10 * (R - fee * e / abs(s - e))
        # E1: ліміт на пів дороги до S2
        lim = e + (s2 - e) / 2; res["E1"] = 0.0
        if s2 != s0:
            for j in range(k0, min(len(t), k0 + 24)):
                if (X["h"][j] >= lim) if sd < 0 else (X["l"][j] <= lim):
                    R, _ = sim(X, j + 1, sd, lim, s2, tp, nb - (j - k0)); res["E1"] = 10 * (R - fee * lim / abs(s2 - lim)); break
        else: res["E1"] = res["S0"]
        # E2: 1h дивергенція CVD у бік угоди після сигналу
        res["E2"] = 0.0; P2 = X["ph"] if sd < 0 else X["pl"]
        cand = P2[(P2 >= k0 - 30) & (P2 < k0 + 24)]
        for a_, b_ in zip(cand[:-1], cand[1:]):
            if b_ < k0 or b_ - a_ < 5: continue
            ok = (X["h"][b_] > X["h"][a_] and X["cv"][b_] < X["cv"][a_]) if sd < 0 else (X["l"][b_] < X["l"][a_] and X["cv"][b_] > X["cv"][a_])
            if not ok: continue
            j = b_ + 3
            if j >= k0 + 24: break
            e2 = X["c"][j]; st = (X["h"][b_] + 0.25 * A) if sd < 0 else (X["l"][b_] - 0.25 * A)
            if (st - e2) * sd >= 0 or (tp - e2) * sd <= 0: break
            R, _ = sim(X, j + 1, sd, e2, st, tp, nb - (j - k0)); res["E2"] = 10 * (R - fee * e2 / abs(st - e2)); break
        res.update(yr=pd.to_datetime(r["ts"], unit="s").year, day=int(r["ts"] // 86400), rs0=abs(s0 - e) / e, rs1=abs(s1 - e) / e, rs2=abs(s2 - e) / e)
        out.append(res)
    return pd.DataFrame(out)
def rep(nm, R, ks):
    print(f"\n=== {nm}: {len(R)} сигналів · стоп зараз медіана {100*R.rs0.median():.2f}% · S1 {100*R.rs1.median():.2f}% · S2 {100*R.rs2.median():.2f}%")
    print("варіант | $ на сигнал | у плюсі | 2022–24 | 2025–26 | разом | падіння | краще за S0 в обох періодах")
    p1 = R.yr <= 2024
    for k in ks:
        x = R[k]; u = x.groupby(R.day).sum().sort_index(); eq = u.cumsum().to_numpy(); dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()
        b = "так" if k != "S0" and x[p1].mean() > R.S0[p1].mean() and x[~p1].mean() > R.S0[~p1].mean() else ""
        print(f"  {k} | ${x.mean():+.2f} | {100*(x>0).mean():.0f}% | {x[p1].mean():+.2f} | {x[~p1].mean():+.2f} | ${x.sum():+,.0f} | ${dd:,.0f} | {b}")
# СВІНГ: угоди swmfe (2022–26), стоп = risk_pct, ціль 6R, до 10 діб
sw = []
for r in SW.itertuples():
    if r.sym not in D: continue
    rp = float(r.risk_pct); sd = int(r.side)
    sw.append(dict(sym=r.sym, ts=float(r.ts), side=sd, s0=(lambda e, rp=rp, sd=sd: e * (1 - sd * rp)), tpR=6.0))
rep("СВІНГ", run(sw, 0.001, 240, False), ["S0", "S1", "S2", "E1", "E2"])
# ДИВЕРГЕНЦІЯ: як надсилається (BTC ≤ +0,44%, без слабких/«вигорілих»), стоп 2×ATR, ціль 6R, 8 діб
bt = D["BTCUSDT"]; bd = pd.Series(bt["c"], index=bt["t"]).groupby(bt["t"] // 86400).last()
cvr = []
for s, X in D.items():
    t1 = X["t"]; d = pd.DataFrame(dict(t=t1, h=X["h"], l=X["l"], c=X["c"]))
    g = d.groupby(d.t // 14400 * 14400).agg(t=("t","first"), h=("h","max"), l=("l","min"), c=("c","last")).reset_index(drop=True)
    a = H[(s.replace("USDT", ""), "1h")] if (s.replace("USDT", ""), "1h") in H else H[(s, "1h")]
    dd_ = pd.DataFrame(a, columns=["t","o","h","l","c","v","tb"]).drop_duplicates("t"); g2 = dd_.groupby(dd_.t // 14400 * 14400).agg(v=("v","sum"), tb=("tb","sum")).reset_index(drop=True)
    if len(g2) != len(g): continue
    h, c = g.h.to_numpy(), g.c.to_numpy(); v, tb = g2.v.to_numpy(), g2.tb.to_numpy(); cv = np.cumsum(2 * tb - v); n = len(c)
    m2 = pd.Series(c).rolling(200).mean().to_numpy(); vm = pd.Series(v).rolling(60).mean().to_numpy(); tt = g.t.to_numpy()
    hp = [i for i in range(3, n - 3) if h[i] == h[i-3:i+4].max()]; busy = -1
    for a_, b_ in zip(hp[:-1], hp[1:]):
        i = b_ + 3
        if not 5 <= b_ - a_ <= 60 or not h[b_] > h[a_] or not cv[b_] < cv[a_] or i + 1 >= n - 50 or i <= busy or np.isnan(m2[i]) or not c[i] < m2[i]: continue
        dd = int(tt[i] // 86400)
        try: b1 = bd.loc[dd] / bd.loc[dd - 1] - 1
        except KeyError: continue
        hh = h[b_] / h[a_] - 1; cd = (cv[a_] - cv[b_]) / (vm[i] + 1e-9)
        if b1 > 0.00436 or cd > 0.5 or (hh < 0.03 and cd < 0.177): continue
        A = X["a4"].asof(int(tt[i + 1]) - 1)
        cvr.append(dict(sym=s, ts=float(tt[i + 1]), side=-1, s0=(lambda e, A=A: e + 2 * A), tpR=6.0, peak=float(h[b_]))); busy = i + 48
rep("ДИВЕРГЕНЦІЯ", run(cvr, 0.0025, 192, True), ["S0", "S1", "S2", "S3", "E1", "E2"])
