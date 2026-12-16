
# ---------- duet v54 СВІНГ У БОКОВИКУ: БЛИЖЧА ЦІЛЬ / КОРОТШЕ ТРИМАТИ (14.12.2026, власниця: «Шукати далі зараз») — записано ДО запуску ----------
# Журнал DY/EB: падіння набору — «пила», коли BTC боком (flat30), стопи з обох боків. Ближча ціль раніше перевірялась лише для ВСІХ угод (гірше).
# Тут вихід змінюється ЛИШЕ для СВІНГів, відкритих, коли BTC у боковику (та сама flat30, що в боті). Решта угод B0 без змін.
# Сітка: ціль k ∈ {1.5, 2, 3, 4, 6}R × тримати ≤ {240, 120, 72, 48} год; умова: «боковик» або «усі СВІНГи» (контроль). Стоп той самий.
# Ризик кожної угоди як у B0 (w2), комісія і проковзування як у боті. Вибір на 2024 (зміна прибутку + 2 × зміна падіння 2024),
# наживо 2025 ← 2024, 2026 ← 2024–25.
pr("\n=== v54 СВІНГ У БОКОВИКУ: БЛИЖЧА ЦІЛЬ ===")
try:
    import numba as _nb
    @_nb.njit(cache=False)
    def _wk(h, l, c, i0, n, sd, e, sl, tp):
        risk = abs(e - sl); m = min(len(c), i0 + n)
        for j in range(i0, m):
            if (l[j] <= sl) if sd > 0 else (h[j] >= sl): return -1.0, 0, j
            if (h[j] >= tp) if sd > 0 else (l[j] <= tp): return sd * (tp - e) / risk, 1, j
        j = m - 1; return sd * (c[j] - e) / risk, 2, j
    RPK = {(s, int(t)): rp for s, t, rp in zip(SW.sym, SW.t_in, SW.risk_pct)}
    S0 = B0[B0.src == "СВІНГ"].copy()
    S0["rp"] = [RPK.get((s, int(t)), np.nan) for s, t in zip(S0.sym, S0.t_in)]
    S0["chop"] = [flat30(int(t // 86400) - 1) for t in S0.t_in]
    pr(f"  СВІНГ у наборі: {len(S0)}, знайдено ризик: {S0.rp.notna().sum()}, відкрито в боковику BTC: {int(S0.chop.sum())} ({100*S0.chop.mean():.0f}%)")
    pr("  як є, СВІНГ у боковику: " + " ".join(f"{y}: {len(g)} угод ${g.u.sum():+.0f} ({100*(g.u > 0).mean():.0f}% у плюсі)" for y, g in S0[S0.chop].groupby("yr")))
    pr("  як є, СВІНГ не в боковику: " + " ".join(f"{y}: {len(g)} угод ${g.u.sum():+.0f} ({100*(g.u > 0).mean():.0f}% у плюсі)" for y, g in S0[~S0.chop].groupby("yr")))
    KS = (1.5, 2.0, 3.0, 4.0, 6.0); HS = (240, 120, 72, 48)
    RES = {}   # (k, hold) -> масиви u, t_out для кожного рядка S0 (nan, якщо не знайдено свічок)
    idx = S0.index.to_numpy(); n_ = len(S0)
    for k in KS:
        for hh in HS: RES[(k, hh)] = (np.full(n_, np.nan), np.full(n_, np.nan))
    pos = {ix: p for p, ix in enumerate(idx)}
    chk = []
    for s, G in S0.groupby("sym"):
        if s not in H1: continue
        a = H1[s]; t, h, l, c = a[:, 0], a[:, 1], a[:, 2], a[:, 3]
        for q in G.itertuples():
            if not np.isfinite(q.rp): continue
            i = int(np.searchsorted(t, q.t_in))
            if i < 1 or i + 2 >= len(t) or abs(t[i] - q.t_in) > 60: continue
            sd = int(q.side); e = c[i - 1]; risk = e * q.rp; sl = e - sd * risk; p = pos[q.Index]
            for k in KS:
                for hh in HS:
                    R, how, j = _wk(h, l, c, i, hh, sd, e, sl, e + sd * k * risk)
                    cs = (FEE + SLP + (SLP if how == 0 else 0.0)) / q.rp
                    RES[(k, hh)][0][p] = q.w2 * 10 * (R - cs); RES[(k, hh)][1][p] = t[j] + 3600
            chk.append((q.u, RES[(6.0, 240)][0][p]))
    ck = np.array(chk)
    pr(f"  перевірка: перерахунок «як є» (6R, 240 год) по {len(ck)} угодах: ${np.nansum(ck[:, 1]):+.0f} проти ${ck[:, 0].sum():+.0f} у наборі, кореляція {np.corrcoef(ck[:, 0], np.nan_to_num(ck[:, 1]))[0, 1]:.2f}")
    REST = B0[B0.src != "СВІНГ"]
    chop = S0.chop.to_numpy(); yr_ = S0.yr.to_numpy()
    def build(k, hh, cond, years=None):
        u_new, to_new = RES[(k, hh)]; m = np.isfinite(u_new) & (chop if cond == "боковик" else True)
        if years is not None: m = m & np.isin(yr_, years)
        S = S0.copy(); S.loc[m, "u"] = u_new[m]; S.loc[m, "t_out"] = to_new[m]
        return pd.concat([REST, S], ignore_index=True)
    def ydd(d_, Y):
        o = d_[d_.yr == Y].sort_values("t_out"); e_ = 4000 + o.u.cumsum().to_numpy()
        return float((e_ - np.maximum.accumulate(np.r_[4000, e_])[1:]).min()) if len(e_) else 0.0
    def yst(d_): return {Y: (float(d_[d_.yr == Y].u.sum()), ydd(d_, Y)) for Y in (2024, 2025, 2026)}
    base_ = yst(B0)
    pr("  база по роках (прибуток / падіння всередині року): " + " · ".join(f"{Y}: {p:+.0f} / {d:.0f}" for Y, (p, d) in base_.items()))
    V = []
    for cond in ("боковик", "усі СВІНГи"):
        for k in KS:
            for hh in HS:
                if k == 6.0 and hh == 240: continue
                d_ = build(k, hh, cond); st = yst(d_)
                sw_ = d_[(d_.src == "СВІНГ")]
                V.append(dict(cond=cond, k=k, hh=hh, st=st, win=100 * (sw_.u > 0).mean(), tot=sum(p for p, _ in st.values())))
    def sc(v, Ys): return sum((v["st"][Y][0] - base_[Y][0]) + 2 * (v["st"][Y][1] - base_[Y][1]) for Y in Ys)
    def lab(v): return f"{v['cond']}: ціль {v['k']:g}R, до {v['hh']} год"
    pr(f"  варіантів: {len(V)} · краще за базу (і прибуток, і падіння) в КОЖНОМУ році: "
       f"{sum(1 for v in V if all(v['st'][Y][0] >= base_[Y][0] and v['st'][Y][1] >= base_[Y][1] for Y in (2024, 2025, 2026)))}")
    pr("  усі варіанти (прибуток по роках / падіння по роках / СВІНГ у плюсі):")
    for v in sorted(V, key=lambda v: -sc(v, (2024,))):
        pr(f"    {lab(v)} · " + " ".join(f"{Y}:{v['st'][Y][0]:+.0f}/{v['st'][Y][1]:.0f}" for Y in (2024, 2025, 2026)) + f" · разом {v['tot']:+.0f} · СВІНГ {v['win']:.0f}%")
    b24 = max(V, key=lambda v: sc(v, (2024,))); b2425 = max(V, key=lambda v: sc(v, (2024, 2025)))
    pr(f"  наживо: 2025 ← {lab(b24)}; 2026 ← {lab(b2425)}")
    u1, t1 = RES[(b24["k"], b24["hh"])]; u2, t2 = RES[(b2425["k"], b2425["hh"])]
    m1 = np.isfinite(u1) & (chop if b24["cond"] == "боковик" else True) & (yr_ == 2025)
    m2 = np.isfinite(u2) & (chop if b2425["cond"] == "боковик" else True) & (yr_ == 2026)
    S = S0.copy(); S.loc[m1, "u"] = u1[m1]; S.loc[m1, "t_out"] = t1[m1]; S.loc[m2, "u"] = u2[m2]; S.loc[m2, "t_out"] = t2[m2]
    LV = pd.concat([REST, S], ignore_index=True); st_l = yst(LV)
    pr("  НАЖИВО по роках (прибуток / падіння): " + " · ".join(f"{Y}: {st_l[Y][0]:+.0f} / {st_l[Y][1]:.0f} (база {base_[Y][0]:+.0f} / {base_[Y][1]:.0f})" for Y in (2025, 2026)))
    show("0 як тепер у боті", B0)
    show("НАЖИВО (2024 як є)", LV)
    show(f"весь період: {lab(b24)}", build(b24["k"], b24["hh"], b24["cond"]))
    if (b2425["k"], b2425["hh"], b2425["cond"]) != (b24["k"], b24["hh"], b24["cond"]):
        show(f"весь період: {lab(b2425)}", build(b2425["k"], b2425["hh"], b2425["cond"]))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v54:", exc); traceback.print_exc()
