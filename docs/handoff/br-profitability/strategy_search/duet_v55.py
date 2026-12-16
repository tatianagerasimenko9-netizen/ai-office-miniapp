
# ---------- duet v55 ІСТОРІЯ СТАКАНУ (bookDepth) НА ВСІХ УГОДАХ НАБОРУ (14.12.2026, власниця: «Шукати далі зараз») — записано ДО запуску ----------
# Раніше bookDepth перевірявся лише на старому TD-V1 (12 монет). Тут — на кожній угоді B0 (як тепер у боті), 2024–26, $4 000.
# Джерело: data.binance.vision futures/um/daily/bookDepth (сумарні заявки в межах ±1…5% від ціни, знімок ~кожні 30 с). Беремо останній знімок ДО входу.
# Ознаки (у бік угоди, тобто для SHORT знак перевернуто):
#   I1 = (покупці 1% − продавці 1%) / сума;  I5 те саме в межах 5%;  dI1 = зміна I1 за 4 год до входу;  L1 = заявки в межах 1% / медіана цієї монети (тонкий стакан).
# Правило: третини за навчальними роками; «гірша третина» ризик ×0,5 або не брати; «краща» ×1,5; або обидва. Вибір на 2024, наживо 2025 ← 2024, 2026 ← 2024–25.
pr("\n=== v55 ІСТОРІЯ СТАКАНУ НА УГОДАХ НАБОРУ ===")
try:
    def _bd(job):
        s, d, tl = job; url = f"https://data.binance.vision/data/futures/um/daily/bookDepth/{s}/{s}-bookDepth-{d}.zip"; raw = get(url); out = []
        if not raw: return out
        try:
            z = zipfile.ZipFile(io.BytesIO(raw)); df = pd.read_csv(z.open(z.namelist()[0]), usecols=["timestamp", "percentage", "notional"])
            df = df[df.percentage.isin([-5, -1, 1, 5])]
            df["t"] = (pd.to_datetime(df["timestamp"], format="%Y-%m-%d %H:%M:%S") - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")
            p = df.pivot_table(index="t", columns="percentage", values="notional", aggfunc="last").sort_index().dropna()
            if len(p) < 10: return out
            tt = p.index.to_numpy(); b1, a1, b5, a5 = p[-1].to_numpy(), p[1].to_numpy(), p[-5].to_numpy(), p[5].to_numpy()
            for t_in in tl:
                j = np.searchsorted(tt, t_in, side="right") - 1
                if j < 0 or t_in - tt[j] > 600: continue
                i1 = (b1[j] - a1[j]) / (b1[j] + a1[j]); i5 = (b5[j] - a5[j]) / (b5[j] + a5[j])
                k = np.searchsorted(tt, t_in - 4 * 3600, side="right") - 1
                di = i1 - (b1[k] - a1[k]) / (b1[k] + a1[k]) if k >= 0 and t_in - 4 * 3600 - tt[k] <= 600 else np.nan
                out.append((s, int(t_in), i1, i5, di, b1[j] + a1[j]))
        except Exception: pass
        return out
    D_ = B0.copy(); D_["day"] = pd.to_datetime(D_.t_in, unit="s").dt.strftime("%Y-%m-%d")
    jobs = [(s, d, sorted(set(int(x) for x in g.t_in))) for (s, d), g in D_.groupby(["sym", "day"])]
    pr(f"  потрібно днів стакану: {len(jobs)} (монета × день входу)")
    rows = []
    with ThreadPoolExecutor(32) as ex:
        for r in ex.map(_bd, jobs): rows.extend(r)
    BK = pd.DataFrame(rows, columns=["sym", "t_in", "i1", "i5", "di", "n1"]).drop_duplicates(["sym", "t_in"])
    BK["L1"] = BK.n1 / BK.groupby("sym").n1.transform("median")
    X = B0.reset_index(drop=True).merge(BK, on=["sym", "t_in"], how="left")
    sd_ = X.side.to_numpy()
    X["I1"] = X.i1 * sd_; X["I5"] = X.i5 * sd_; X["dI1"] = X.di * sd_
    pr(f"  угод зі стаканом: {X.i1.notna().sum()} з {len(X)} · по роках " + " ".join(f"{y}:{100*g.i1.notna().mean():.0f}%" for y, g in X.groupby("yr"))
       + " · по джерелах " + " ".join(f"{s}:{100*g.i1.notna().mean():.0f}%" for s, g in X.groupby("src")))
    FEAT = ["I1", "I5", "dI1", "L1"]
    for f in FEAT:
        v = X[X[f].notna()]
        if len(v) < 100: pr(f"  {f}: замало даних"); continue
        q1, q2 = np.quantile(v[f], [1 / 3, 2 / 3]); grp = np.where(v[f] <= q1, "нижня", np.where(v[f] >= q2, "верхня", "середня"))
        pr(f"  {f} (пороги {q1:+.3f} / {q2:+.3f}, усі роки — лише для опису): " + " · ".join(
            f"{gname}: " + " ".join(f"{y}:${g.u.mean():+.2f}({100*(g.u > 0).mean():.0f}%)" for y, g in v[grp == gname].groupby("yr")) for gname in ("нижня", "середня", "верхня")))
    def ydd(d_, Y):
        o = d_[d_.yr == Y].sort_values("t_out"); e_ = 4000 + o.u.cumsum().to_numpy()
        return float((e_ - np.maximum.accumulate(np.r_[4000, e_])[1:]).min()) if len(e_) else 0.0
    def yst(d_): return {Y: (float(d_[d_.yr == Y].u.sum()), ydd(d_, Y)) for Y in (2024, 2025, 2026)}
    base_ = yst(X)
    pr("  база (прибуток/падіння по роках): " + " ".join(f"{Y}:{base_[Y][0]:+.0f}/{base_[Y][1]:.0f}" for Y in (2024, 2025, 2026)))
    def apply(f, act, lo, hi, worst, years=None):
        x = X[f].to_numpy(); ok = np.isfinite(x)
        if years is not None: ok = ok & np.isin(X.yr.to_numpy(), years)
        bad = ok & ((x <= lo) if worst == "нижня" else (x >= hi)); good = ok & ((x >= hi) if worst == "нижня" else (x <= lo))
        d_ = X
        if act in ("half", "both"): d_ = scale(d_, bad, 0.5)
        if act in ("best", "both"): d_ = scale(d_, good, 1.5)
        if act == "skip": d_ = d_[~bad]
        return d_
    def rule(f, act, tr_years):
        v = X[X[f].notna() & X.yr.isin(tr_years)]
        if len(v) < 60: return None
        lo, hi = np.quantile(v[f], [1 / 3, 2 / 3]); mlo, mhi = v[v[f] <= lo].u.mean(), v[v[f] >= hi].u.mean()
        return (lo, hi, "нижня" if mlo < mhi else "верхня")
    def sc(st, Ys): return sum((st[Y][0] - base_[Y][0]) + 2 * (st[Y][1] - base_[Y][1]) for Y in Ys)
    ACTS = {"half": "гірша третина ×0,5", "skip": "гірша третина не брати", "best": "краща третина ×1,5", "both": "×0,5 гірша і ×1,5 краща"}
    pr("  правила, пороги з 2024 (прибуток/падіння по роках):")
    C24 = []
    for f in FEAT:
        r = rule(f, None, [2024])
        if r is None: continue
        for act in ACTS:
            st = yst(apply(f, act, *r)); C24.append((sc(st, (2024,)), f, act, st, r))
            pr(f"    {f} {ACTS[act]} (гірша: {r[2]}): " + " ".join(f"{Y}:{st[Y][0]:+.0f}/{st[Y][1]:.0f}" for Y in (2024, 2025, 2026)))
    if C24:
        _, f1, a1, _, _ = max(C24, key=lambda z: z[0])
        C2 = []
        for f in FEAT:
            r = rule(f, None, [2024, 2025])
            if r is None: continue
            for act in ACTS: C2.append((sc(yst(apply(f, act, *r)), (2024, 2025)), f, act))
        _, f2, a2 = max(C2, key=lambda z: z[0])
        r1 = rule(f1, None, [2024]); r2 = rule(f2, None, [2024, 2025])
        pr(f"  наживо: 2025 ← {f1} {ACTS[a1]}; 2026 ← {f2} {ACTS[a2]}")
        L25 = apply(f1, a1, *r1, years=[2025]); L26 = apply(f2, a2, *r2, years=[2026])
        LV = pd.concat([X[X.yr == 2024], L25[L25.yr == 2025], L26[L26.yr == 2026]], ignore_index=True); st_l = yst(LV)
        pr("  НАЖИВО по роках (прибуток / падіння): " + " · ".join(f"{Y}: {st_l[Y][0]:+.0f} / {st_l[Y][1]:.0f} (база {base_[Y][0]:+.0f} / {base_[Y][1]:.0f})" for Y in (2025, 2026)))
        show("0 як тепер у боті", X)
        show("НАЖИВО стакан (2024 як є)", LV)
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v55:", exc); traceback.print_exc()
