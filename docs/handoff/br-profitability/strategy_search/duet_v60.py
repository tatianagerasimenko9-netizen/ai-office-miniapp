# ---------- duet v60 ТИЖДЕНЬ ДО ЕКСПІРАЦІЇ НА РАНІШІЙ ІСТОРІЇ 2022–2023 (14.12.2026) — записано ДО запуску ----------
# Правило знайдено на 2024–26. Тут перевірка на роках, яких відбір не бачив: набір без ІНТРАДЕЮ (ALL: СВІНГ, ВІДСКОК, ПОВТОР…) 2022-02…2026-11, ризик $10.
pr("\n=== v60 ТИЖДЕНЬ ДО ЕКСПІРАЦІЇ НА 2022–2023 ===")
try:
    def last_fri_8(y, m):
        d = pd.Timestamp(year=y, month=m, day=1) + pd.offsets.MonthEnd(0)
        while d.dayofweek != 4: d -= pd.Timedelta(days=1)
        return int((d + pd.Timedelta(hours=8)).timestamp())
    E0 = np.array(sorted(last_fri_8(y, m) for y in range(2021, 2028) for m in range(1, 13)))
    Z = ALL.copy(); Z["yr"] = pd.to_datetime(Z.t_in, unit="s").dt.year
    if "t_out" not in Z.columns: Z["t_out"] = Z.t_in
    tin = Z.t_in.to_numpy()
    pr(f"  угод {len(Z)}; джерела: " + ", ".join(f"{k} {v}" for k, v in Z.src.value_counts().items()))
    def ydd2(d_, Y):
        o = d_[d_.yr == Y].sort_values("t_out"); e_ = 4000 + o.u.cumsum().to_numpy()
        return float((e_ - np.maximum.accumulate(np.r_[4000, e_])[1:]).min()) if len(e_) else 0.0
    for sh in (0, -7, -14, -21, 7):
        E = E0 + sh * 86400; w = ((E[np.searchsorted(E, tin)] - tin) / 86400) <= 7
        d_ = Z.copy(); d_["u"] = np.where(w, d_.u, d_.u * 0.75)
        pr(f"  зсув {sh:+d}: " + " · ".join(f"{Y}: вікно ${Z.u[(Z.yr == Y).to_numpy() & w].mean():+.2f} / інші ${Z.u[(Z.yr == Y).to_numpy() & ~w].mean():+.2f}; приб/пад {d_[d_.yr == Y].u.sum() / max(1, -ydd2(d_, Y)):.2f} (база {Z[Z.yr == Y].u.sum() / max(1, -ydd2(Z, Y)):.2f})" for Y in range(2022, 2027)))
    E = E0; w = ((E[np.searchsorted(E, tin)] - tin) / 86400) <= 7
    for s_, g in Z.groupby("src"):
        ww = w[g.index.to_numpy()] if False else w[(Z.src == s_).to_numpy()]
        pr(f"  {s_}: " + " · ".join(f"{Y}: {g.u[(g.yr == Y).to_numpy() & ww].mean() - g.u[(g.yr == Y).to_numpy() & ~ww].mean():+.2f}" for Y in range(2022, 2027)))
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v60:", exc); traceback.print_exc()
