# ---------- duet v58 ПЕРЕВІРКА ЕКСПІРАЦІЇ, ПРЕМІЯ Ф'ЮЧЕРСА, «ПАМ'ЯТЬ» МОНЕТИ (14.12.2026) — записано ДО запуску ----------
# E. v56 показав: угоди набору за ≤7 днів до місячної експірації кращі в усі три роки. На сирих сигналах СВІНГу 2022–26 це НЕ стійко
#    (2023 і 2025 навпаки, пораховано з swmfe_trades.csv). Тут: розклад за джерелами набору і правило, записане наперед: «≤7 днів → ×1,5».
# P. Премія ф'ючерса до індексу (premiumIndexKlines, 1 год): у бік угоди в мить входу, відхилення від медіани монети за 30 днів, зміна за 24 год.
#    Фандінг уже перевіряли (стор. 76 журналу); премія — щогодинна, а не раз на 8 год, і відхилення від звичного для монети.
# K. «Пам'ять» монети в самому наборі: результат останньої закритої угоди на цій монеті (будь-яке джерело) і сума за 60 днів.
pr("\n=== v58 ЕКСПІРАЦІЯ ЗА ДЖЕРЕЛАМИ, ПРЕМІЯ Ф'ЮЧЕРСА, ПАМ'ЯТЬ МОНЕТИ ===")
def _ydd(d_, Y):
    o = d_[d_.yr == Y].sort_values("t_out"); e_ = 4000 + o.u.cumsum().to_numpy()
    return float((e_ - np.maximum.accumulate(np.r_[4000, e_])[1:]).min()) if len(e_) else 0.0
def _yst(d_): return {Y: (float(d_[d_.yr == Y].u.sum()), _ydd(d_, Y)) for Y in (2024, 2025, 2026)}
_ACTS = {"half": "гірша третина ×0,5", "skip": "гірша третина не брати", "best": "краща третина ×1,5", "both": "×0,5 гірша і ×1,5 краща"}
def evalfeat(X, FEAT, title):
    base_ = _yst(X)
    pr(f"  [{title}] база: " + " ".join(f"{Y}:{base_[Y][0]:+.0f}/{base_[Y][1]:.0f}" for Y in (2024, 2025, 2026)))
    for f in FEAT:
        v = X[X[f].notna()]
        if len(v) < 100: pr(f"    {f}: замало даних ({len(v)})"); continue
        q1, q2 = np.quantile(v[f], [1 / 3, 2 / 3]); grp = np.where(v[f] <= q1, "нижня", np.where(v[f] >= q2, "верхня", "середня"))
        pr(f"    {f} [{len(v)} угод; пороги {q1:+.3f}/{q2:+.3f}, опис]: " + " · ".join(
            f"{g_}: " + " ".join(f"{y}:${g.u.mean():+.2f}({100*(g.u > 0).mean():.0f}%)" for y, g in v[grp == g_].groupby("yr")) for g_ in ("нижня", "середня", "верхня")))
    def apply(f, act, lo, hi, worst, years=None):
        x = X[f].to_numpy(dtype=float); ok = np.isfinite(x)
        if years is not None: ok = ok & np.isin(X.yr.to_numpy(), years)
        bad = ok & ((x <= lo) if worst == "нижня" else (x >= hi)); good = ok & ((x >= hi) if worst == "нижня" else (x <= lo))
        d_ = X
        if act in ("half", "both"): d_ = scale(d_, bad, 0.5)
        if act in ("best", "both"): d_ = scale(d_, good, 1.5)
        if act == "skip": d_ = d_[~bad]
        return d_
    def rule(f, tr):
        v = X[X[f].notna() & X.yr.isin(tr)]
        if len(v) < 60: return None
        lo, hi = np.quantile(v[f], [1 / 3, 2 / 3]); return (lo, hi, "нижня" if v[v[f] <= lo].u.mean() < v[v[f] >= hi].u.mean() else "верхня")
    def sc(st, Ys): return sum((st[Y][0] - base_[Y][0]) + 2 * (st[Y][1] - base_[Y][1]) for Y in Ys)
    C1, C2 = [], []
    for f in FEAT:
        r1 = rule(f, [2024]); r2 = rule(f, [2024, 2025])
        if r1 is None or r2 is None: continue
        for a in _ACTS:
            st = _yst(apply(f, a, *r1)); C1.append((sc(st, (2024,)), f, a, r1))
            pr(f"    {f} {_ACTS[a]} (гірша {r1[2]}): " + " ".join(f"{Y}:{st[Y][0]:+.0f}/{st[Y][1]:.0f}" for Y in (2024, 2025, 2026)))
            C2.append((sc(_yst(apply(f, a, *r2)), (2024, 2025)), f, a, r2))
    if not C1: return None
    _, f1, a1, r1 = max(C1, key=lambda z: z[0]); _, f2, a2, r2 = max(C2, key=lambda z: z[0])
    L25 = apply(f1, a1, *r1, years=[2025]); L26 = apply(f2, a2, *r2, years=[2026])
    LV = pd.concat([X[X.yr == 2024], L25[L25.yr == 2025], L26[L26.yr == 2026]], ignore_index=True); st = _yst(LV)
    pr(f"    наживо: 2025 ← {f1} {_ACTS[a1]}; 2026 ← {f2} {_ACTS[a2]}")
    pr("    НАЖИВО: " + " · ".join(f"{Y}: {st[Y][0]:+.0f} / {st[Y][1]:.0f} (база {base_[Y][0]:+.0f} / {base_[Y][1]:.0f})" for Y in (2025, 2026)))
    pr("    прибуток/падіння наживо: " + " · ".join(f"{Y}: {st[Y][0]/max(1,-st[Y][1]):.2f} (база {base_[Y][0]/max(1,-base_[Y][1]):.2f})" for Y in (2025, 2026)))
    show(f"НАЖИВО {title} (2024 як є)", LV)
    return LV
X = B0.reset_index(drop=True).copy(); X["sym"] = np.array([str(v) for v in X.sym], dtype=object)
try:
    def last_fri_8(y, m):
        d = pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)
        while d.dayofweek != 4: d -= pd.Timedelta(days=1)
        return int((d + pd.Timedelta(hours=8)).timestamp())
    EXPS = np.array(sorted(last_fri_8(y, m) for y in range(2023, 2028) for m in range(1, 13)))
    X["DEXP"] = (EXPS[np.searchsorted(EXPS, X.t_in.to_numpy())] - X.t_in.to_numpy()) / 86400
    wk = X.DEXP <= 7
    for src_, g in X.groupby("src"):
        pr(f"  E {src_}: " + " · ".join(f"{y}: тиждень ${x[x.DEXP <= 7].u.mean():+.2f} ({(x.DEXP <= 7).sum()}) / інші ${x[x.DEXP > 7].u.mean():+.2f}" for y, x in g.groupby("yr")))
    for nm_, d_ in (("0 як тепер у боті", X), ("E тиждень до експірації ×1,5", scale(X, wk.to_numpy(), 1.5)), ("E інші дні ×0,75", scale(X, (~wk).to_numpy(), 0.75))):
        show(nm_, d_); st = _yst(d_); pr("      прибуток/падіння: " + " ".join(f"{Y}:{st[Y][0]/max(1,-st[Y][1]):.2f}" for Y in (2024, 2025, 2026)))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v58 E:", exc); traceback.print_exc()
try:
    def _get1(url):
        try: return urllib.request.urlopen(url, timeout=20).read()
        except urllib.error.HTTPError as e_: return ("ERR", str(e_.code))
        except Exception as e_: return ("ERR", str(e_)[:60])
    def _pi(j):
        s_, ym = j; raw = _get1(f"https://data.binance.vision/data/futures/um/monthly/premiumIndexKlines/{s_}/1h/{s_}-1h-{ym}.zip"); out = []
        if isinstance(raw, bytes):
            try:
                for ln in zipfile.ZipFile(io.BytesIO(raw)).read(f"{s_}-1h-{ym}.csv").decode().splitlines():
                    p = ln.split(",")
                    try: out.append((s_, int(p[0]) // 1000, float(p[4])))
                    except ValueError: pass
            except Exception: pass
        return out
    probe = _get1("https://data.binance.vision/data/futures/um/monthly/premiumIndexKlines/BTCUSDT/1h/BTCUSDT-1h-2025-06.zip")
    pr("  P: пробний місяць премії BTC: " + ("є" if isinstance(probe, bytes) else f"немає ({probe[1]})"))
    if isinstance(probe, bytes):
        yms = [d.strftime("%Y-%m") for d in pd.date_range("2023-11-01", "2026-11-01", freq="MS")]
        jobs = [(s_, ym) for s_ in sorted(set(X.sym)) if s_.endswith("USDT") for ym in yms]; PI = []
        with ThreadPoolExecutor(24) as ex:
            for r_ in ex.map(_pi, jobs): PI.extend(r_)
        PI = pd.DataFrame(PI, columns=["sym", "t", "p"]).drop_duplicates(["sym", "t"]).sort_values(["sym", "t"])
        pr(f"  P: годин премії {len(PI)} по {PI.sym.nunique()} монетах")
        prem, pz, dp = np.full(len(X), np.nan), np.full(len(X), np.nan), np.full(len(X), np.nan)
        for s_, g in PI.groupby("sym"):
            t_ = g.t.to_numpy(); p_ = g.p.to_numpy(); med = pd.Series(p_).rolling(720, min_periods=300).median().to_numpy()
            ix = np.where(X.sym.to_numpy() == s_)[0]
            j = np.searchsorted(t_, X.t_in.to_numpy()[ix], side="right") - 2        # остання ЗАКРИТА година до входу
            ok = (j >= 24) & (X.t_in.to_numpy()[ix] - t_[np.maximum(j, 0)] <= 3 * 3600)
            sd_ = X.side.to_numpy()[ix]; jj = np.maximum(j, 24)
            prem[ix] = np.where(ok, sd_ * p_[jj] * 1e4, np.nan); pz[ix] = np.where(ok, sd_ * (p_[jj] - med[jj]) * 1e4, np.nan); dp[ix] = np.where(ok, sd_ * (p_[jj] - p_[jj - 24]) * 1e4, np.nan)
        X["PREM"] = prem; X["PREMZ"] = pz; X["PREM24"] = dp
        pr(f"  P: премію знайдено для {np.isfinite(prem).sum()} з {len(X)} угод; медіана в бік угоди {np.nanmedian(prem):+.1f} б.п.")
        evalfeat(X, ["PREM", "PREMZ", "PREM24"], "P премія ф'ючерса")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v58 P:", exc); traceback.print_exc()
try:
    tin = X.t_in.to_numpy(); tout = X.t_out.to_numpy(); u_ = X.u.to_numpy(); sy = X.sym.to_numpy()
    last, s60 = np.full(len(X), np.nan), np.full(len(X), np.nan)
    for s_ in np.unique(sy):
        if not s_.endswith("USDT"): continue
        ix = np.where(sy == s_)[0]; oo = ix[np.argsort(tout[ix])]; ts_ = tout[oo]; cs_ = np.r_[0, np.cumsum(u_[oo])]
        for k in ix:
            b = np.searchsorted(ts_, tin[k], side="left")
            if b == 0: continue
            last[k] = u_[oo[b - 1]]; a = np.searchsorted(ts_, tin[k] - 60 * 86400, side="left"); s60[k] = cs_[b] - cs_[a]
    X["LASTSYM"] = last; X["SYM60"] = s60
    pr(f"  K: є попередня угода на монеті в {np.isfinite(last).sum()} з {len(X)}")
    evalfeat(X, ["LASTSYM", "SYM60"], "K пам'ять монети")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v58 K:", exc); traceback.print_exc()
# ---------- duet v59 ПЕРЕВІРКА ТИЖНЯ ДО ЕКСПІРАЦІЇ «ПІДСТАВНИМИ» ТИЖНЯМИ (14.12.2026) — записано ДО запуску ----------
# Якщо тиждень до місячної експірації справді особливий, то він має бути кращим за такі самі 7-денні вікна, зсунуті на 1, 2, 3 тижні.
# Якщо зсунуті вікна дають схожий виграш — це випадковість календаря, а не експірація.
pr("\n=== v59 ТИЖДЕНЬ ДО ЕКСПІРАЦІЇ ПРОТИ ЗСУНУТИХ ТИЖНІВ ===")
def _ydd(d_, Y):
    o = d_[d_.yr == Y].sort_values("t_out"); e_ = 4000 + o.u.cumsum().to_numpy()
    return float((e_ - np.maximum.accumulate(np.r_[4000, e_])[1:]).min()) if len(e_) else 0.0
X = B0.reset_index(drop=True).copy()
try:
    def last_fri_8(y, m):
        d = pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)
        while d.dayofweek != 4: d -= pd.Timedelta(days=1)
        return int((d + pd.Timedelta(hours=8)).timestamp())
    E0 = np.array(sorted(last_fri_8(y, m) for y in range(2023, 2028) for m in range(1, 13)))
    tin = X.t_in.to_numpy()
    for sh in (0, -7, -14, -21, 7):
        E = E0 + sh * 86400; dx = (E[np.searchsorted(E, tin)] - tin) / 86400; w = dx <= 7
        d_ = scale(X, ~w, 0.75)
        parts = []
        for Y in (2024, 2025, 2026):
            m = X.yr.to_numpy() == Y
            parts.append(f"{Y}: вікно ${X.u[m & w].mean():+.2f} ({(m & w).sum()}) / інші ${X.u[m & ~w].mean():+.2f}; «інші ×0,75» приб/пад {d_[d_.yr == Y].u.sum() / max(1, -_ydd(d_, Y)):.2f} (база {X[X.yr == Y].u.sum() / max(1, -_ydd(X, Y)):.2f})")
        pr(f"  зсув {sh:+d} днів: " + " · ".join(parts))
    srcs = ["СВІНГ", "ІНТРАДЕЙ"]
    for sh in (0, -7, -14, -21):
        E = E0 + sh * 86400; dx = (E[np.searchsorted(E, tin)] - tin) / 86400; w = dx <= 7
        pr(f"  зсув {sh:+d} за джерелами: " + " · ".join(f"{s_} " + " ".join(f"{Y}:{X.u[(X.src == s_) & (X.yr == Y) & w].mean() - X.u[(X.src == s_) & (X.yr == Y) & ~w].mean():+.2f}" for Y in (2024, 2025, 2026)) for s_ in srcs))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v59:", exc); traceback.print_exc()
