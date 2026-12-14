# ---------- duet v57 СТАН САМОЇ СИСТЕМИ І СТРУКТУРА РИНКУ (14.12.2026, власниця: «шукай те, що ми не перевіряли») — записано ДО запуску ----------
# Інший погляд: не «яка монета», а «в якому стані весь набір і весь ринок у мить входу».
# S1 PL7 / PL30: закритий результат набору за 7 / 30 днів до входу ($). S2 PLS30: те саме лише свого боку. S3 LOS10: скільки з 10 останніх закритих угод свого боку в мінусі.
# S4 DDNOW: наскільки набір нижче свого піку в мить входу ($, лише закриті угоди).
#   Журнал: пауза після збитків шкодить, після серії стопів сигнали не гірші (BZ). Тут перевіряю протилежне: БІЛЬШИЙ ризик після поганого періоду / менший після хорошого.
# M1 DISP: розкид 7-денних змін ціни між усіма монетами (наскільки монети йдуть «кожна своєю дорогою»).
# M2 MCORR: середня кореляція всіх монет між собою за 30 днів (ринок «одним стадом» чи ні). Журнал має лише кореляцію монети з BTC (v38–39).
# Однакова оцінка: третини з навчальних років; ×0,5 / не брати гірші, ×1,5 кращі; вибір на 2024; наживо 2025 ← 2024, 2026 ← 2024–25.
pr("\n=== v57 СТАН НАБОРУ І СТРУКТУРА РИНКУ ===")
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
X = B0.reset_index(drop=True).copy()
try:
    tin = X.t_in.to_numpy(); tout = X.t_out.to_numpy(); u_ = X.u.to_numpy(); sd = X.side.to_numpy()
    o = np.argsort(tout); to_s = tout[o]; cu = np.r_[0, np.cumsum(u_[o])]; pk = np.maximum.accumulate(cu)
    def plwin(t, days):
        a = np.searchsorted(to_s, t - days * 86400, side="left"); b = np.searchsorted(to_s, t, side="left"); return cu[b] - cu[a]
    X["PL7"] = [plwin(t, 7) for t in tin]; X["PL30"] = [plwin(t, 30) for t in tin]
    X["DDNOW"] = [cu[np.searchsorted(to_s, t, side="left")] - pk[np.searchsorted(to_s, t, side="left")] for t in tin]
    pls, los = np.full(len(X), np.nan), np.full(len(X), np.nan)
    for s_ in (1, -1):
        m = sd == s_; oi = np.where(m)[0]; oo = oi[np.argsort(tout[oi])]; ts_ = tout[oo]; us_ = u_[oo]; cs_ = np.r_[0, np.cumsum(us_)]
        for k in oi:
            b = np.searchsorted(ts_, tin[k], side="left"); a = np.searchsorted(ts_, tin[k] - 30 * 86400, side="left"); pls[k] = cs_[b] - cs_[a]
            if b >= 10: los[k] = float((us_[b - 10:b] < 0).sum())
    X["PLS30"] = pls; X["LOS10"] = los
    pr(f"  S: медіана PL7 ${np.median(X.PL7):+.0f}, PL30 ${np.median(X.PL30):+.0f}, DDNOW ${np.median(X.DDNOW):.0f}, LOS10 {np.nanmedian(los):.0f} з 10")
    evalfeat(X, ["PL7", "PL30", "PLS30", "LOS10", "DDNOW"], "S стан набору")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v57 S:", exc); traceback.print_exc()
try:
    DCL = {}
    for s_, a_ in H1.items():
        DCL[s_] = pd.Series(a_[:, 3], index=(a_[:, 0] // 86400).astype(int)).groupby(level=0).last()
    DCL = pd.DataFrame(DCL).sort_index(); DR = np.log(DCL).diff()
    R7 = np.log(DCL).diff(7); disp = R7.std(axis=1, skipna=True).where(R7.notna().sum(axis=1) >= min(15, R7.shape[1] - 1))
    v_bask = DR.mean(axis=1).rolling(30, min_periods=25).var(); v_mean = DR.rolling(30, min_periods=25).var().mean(axis=1)
    N_ = DR.notna().sum(axis=1).astype(float); rat = v_bask / v_mean
    mcorr = ((rat * N_ - 1) / (N_ - 1)).where(N_ >= min(15, DR.shape[1] - 1))             # середня попарна кореляція: var(кошика)/сер.var = (1+(N−1)ρ)/N
    dd_ = (X.t_in // 86400).astype(int) - 1
    X["DISP"] = disp.reindex(dd_).to_numpy(); X["MCORR"] = mcorr.reindex(dd_).to_numpy()
    pr(f"  M: розкид 7 днів медіана {100*np.nanmedian(X.DISP):.1f}%; середня кореляція монет медіана {np.nanmedian(X.MCORR):+.2f} (від {np.nanmin(X.MCORR):+.2f} до {np.nanmax(X.MCORR):+.2f})")
    evalfeat(X, ["DISP", "MCORR"], "M структура ринку")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v57 M:", exc); traceback.print_exc()
