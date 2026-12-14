
# ---------- duet v53 ХЕДЖ БІТКОЇНОМ ПРИ ПЕРЕКОСІ (14.12.2026, власниця: «Шукай далі, що може покращити») — записано ДО запуску ----------
# Набір B0 (як тепер у боті) часто стоїть багатьма угодами в один бік; падіння приходять, коли весь ринок іде проти.
# Ідея: кожні 4 год рахуємо чистий перекіс N = Σ side × w2 по відкритих угодах B0 і тримаємо протилежну позицію в BTCUSDT-ф'ючерсі:
#   H = −sign(N) × c × max(0, |N| − K)   («надлишок»)   або   H = −sign(N) × c × |N|, якщо |N| ≥ K   («повний»).
#   c ∈ {50, 100, 200, 400} $ на одну чисту угоду, K ∈ {0, 5, 10, 20}; бік: обидва / лише коли перекіс у LONG / лише в SHORT.
# Ціна BTC — закриття справжніх годинних свічок Binance. Витрати: |зміна H| × (FEE + SLP)/2 на кожну перебудову + справжній фандинг BTCUSDT (кожні 8 год).
# Вибір на 2024 (зміна прибутку + 2 × зміна падіння 2024), наживо: 2025 ← 2024, 2026 ← 2024–25. Хедж додається до B0 денними рядками.
pr("\n=== v53 ХЕДЖ БІТКОЇНОМ ПРИ ПЕРЕКОСІ ===")
try:
    import numba as _nb
    @_nb.njit(cache=False)
    def _hsim(Nk, pk, frk, c, K, mode, sgn, cst):
        n = len(Nk); pnl = np.zeros(n); Hp = 0.0; turn = 0.0; expo = 0.0
        for k in range(n - 1):
            N = Nk[k]; a = abs(N); s = 1.0 if N > 0 else (-1.0 if N < 0 else 0.0)
            ok = (sgn == 0) or (sgn == 1 and N > 0) or (sgn == -1 and N < 0)
            if not ok: H = 0.0
            elif mode == 0: H = -s * c * max(0.0, a - K)
            else: H = -s * c * a if a >= K else 0.0
            cc = abs(H - Hp) * cst; turn += abs(H - Hp); expo += abs(H)
            pnl[k] = H * (pk[k + 1] / pk[k] - 1.0) - cc - H * frk[k]
            Hp = H
        return pnl, turn, expo
    t0_ = int(pd.Timestamp("2024-01-01").timestamp()); t1_ = int(B0.t_out.max()) + 86400
    TK = np.arange(t0_, t1_, 4 * 3600)
    ev_t = np.r_[B0.t_in.to_numpy(), B0.t_out.to_numpy()].astype(np.int64)
    ev_v = np.r_[(B0.side * B0.w2).to_numpy(), -(B0.side * B0.w2).to_numpy()].astype(float)
    o_ = np.argsort(ev_t, kind="stable"); ev_t, cs_ = ev_t[o_], np.cumsum(ev_v[o_])
    ix_ = np.searchsorted(ev_t, TK, side="right") - 1; NK = np.where(ix_ >= 0, cs_[np.maximum(ix_, 0)], 0.0)
    bb_ = H1["BTCUSDT"]; bt_o, bc_o = bb_[:, 0].astype(np.int64), bb_[:, 3]
    j_ = np.searchsorted(bt_o, TK - 3600, side="right") - 1; PK = bc_o[np.maximum(j_, 0)]
    good_ = (j_ >= 0) & (TK - 3600 - bt_o[np.maximum(j_, 0)] <= 6 * 3600)
    pr(f"  4-год точок: {len(TK)}, з ціною BTC: {good_.sum()} · чистий перекіс: медіана |N| {np.median(np.abs(NK)):.1f}, 90% {np.quantile(np.abs(NK), .9):.1f}, макс {np.abs(NK).max():.1f}"
       f" · LONG-перекіс {100*(NK > 0).mean():.0f}% часу, SHORT {100*(NK < 0).mean():.0f}%")
    # справжній фандинг BTCUSDT
    def _fr(ym):
        raw = get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{ym}.zip"); out = []
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for ln in z.read(z.namelist()[0]).decode().splitlines()[1:]:
                p = ln.split(",")
                try: out.append((int(p[0]) // 1000, float(p[-1])))
                except Exception: pass
        return out
    yms_ = sorted({pd.Timestamp(t, unit="s").strftime("%Y-%m") for t in TK})
    FRL = []
    with ThreadPoolExecutor(16) as ex:
        for r in ex.map(_fr, yms_): FRL.extend(r)
    FRA = np.array(sorted(FRL)) if FRL else np.zeros((0, 2))
    FRK = np.zeros(len(TK))
    if len(FRA):
        a_ = np.searchsorted(FRA[:, 0], TK, side="right"); b_ = np.searchsorted(FRA[:, 0], np.r_[TK[1:], TK[-1] + 4 * 3600], side="right"); cf_ = np.r_[0, np.cumsum(FRA[:, 1])]
        FRK = cf_[b_] - cf_[a_]
    pr(f"  фандинг BTCUSDT: {len(FRA)} записів, місяців {len(yms_)}; у середньому за добу {100 * FRK.sum() / max(1, len(TK) / 6):.4f}%" + ("" if len(FRA) else " — ФАНДИНГ НЕ ЗАВАНТАЖЕНО, рахую без нього"))
    PKc = np.where(good_, PK, np.nan); PKc = pd.Series(PKc).ffill().bfill().to_numpy()
    CST = (FEE + SLP) / 2
    day_ = (TK // 86400).astype(np.int64)
    def hrows(pnl):
        g = pd.Series(pnl).groupby(day_).sum(); t_ = g.index.to_numpy() * 86400 + 86399
        return pd.DataFrame({"src": "ХЕДЖ", "sym": "BTCUSDT", "side": 0, "t_in": t_, "t_out": t_, "u": g.to_numpy(), "yr": pd.to_datetime(t_, unit="s").year, "w2": 0.0}).query("u != 0")
    cols_ = ["src", "sym", "side", "t_in", "t_out", "u", "yr", "w2"]
    B0c = B0[cols_].copy()
    def ydd(d_, Y):
        o = d_[d_.yr == Y].sort_values("t_out"); e = 4000 + o.u.cumsum().to_numpy()
        return float((e - np.maximum.accumulate(np.r_[4000, e])[1:]).min()) if len(e) else 0.0
    def yst(d_):
        return {Y: (float(d_[d_.yr == Y].u.sum()), ydd(d_, Y)) for Y in (2024, 2025, 2026)}
    base_ = yst(B0c)
    pr("  база по роках (прибуток / падіння всередині року): " + " · ".join(f"{Y}: {p:+.0f} / {d:.0f}" for Y, (p, d) in base_.items()))
    VAR = []
    for c in (50.0, 100.0, 200.0, 400.0):
        for K in (0.0, 5.0, 10.0, 20.0):
            for mode in (0, 1):
                for sgn in (0, 1, -1):
                    if mode == 1 and K == 0.0: continue
                    pnl, turn, expo = _hsim(NK, PKc, FRK, c, K, mode, sgn, CST)
                    d_ = pd.concat([B0c, hrows(pnl)], ignore_index=True); st = yst(d_)
                    hp = pd.Series(pnl).groupby(pd.to_datetime(TK, unit="s").year).sum()
                    VAR.append(dict(c=c, K=K, mode=mode, sgn=sgn, st=st, hp=hp, pnl=pnl, d=d_, turn=turn, avg=expo / len(TK)))
    nm_m = {0: "надлишок", 1: "повний"}; nm_s = {0: "обидва боки", 1: "лише LONG-перекіс", -1: "лише SHORT-перекіс"}
    def lab(v): return f"c=${v['c']:.0f} K={v['K']:.0f} {nm_m[v['mode']]} {nm_s[v['sgn']]}"
    def score(v, Ys):
        return sum((v["st"][Y][0] - base_[Y][0]) + 2 * (v["st"][Y][1] - base_[Y][1]) for Y in Ys)
    pr(f"  варіантів: {len(VAR)}")
    allpos = [v for v in VAR if all(v["st"][Y][1] > base_[Y][1] for Y in (2024, 2025, 2026))]
    pr(f"  менше падіння в КОЖНОМУ році: {len(allpos)} з {len(VAR)}; з них ще й прибуток не нижчий за базу на 3 роки: "
       f"{sum(1 for v in allpos if sum(v['st'][Y][0] for Y in base_) >= sum(p for p, _ in base_.values()))}")
    pr("  10 найкращих за 2024 (вибір):")
    for v in sorted(VAR, key=lambda v: -score(v, (2024,)))[:10]:
        pr(f"    {lab(v)} · хедж за роки " + " ".join(f"{y}:{x:+.0f}" for y, x in v["hp"].items()) + " · падіння по роках " +
           " ".join(f"{Y}:{v['st'][Y][1]:.0f}" for Y in (2024, 2025, 2026)) + f" · середня позиція ${v['avg']:.0f}")
    pr("  5 найкращих за 2024–2026 разом (лише для довідки, не вибір):")
    for v in sorted(VAR, key=lambda v: -score(v, (2024, 2025, 2026)))[:5]:
        pr(f"    {lab(v)} · хедж за роки " + " ".join(f"{y}:{x:+.0f}" for y, x in v["hp"].items()) + " · падіння по роках " +
           " ".join(f"{Y}:{v['st'][Y][1]:.0f}" for Y in (2024, 2025, 2026)))
    b24 = max(VAR, key=lambda v: score(v, (2024,))); b2425 = max(VAR, key=lambda v: score(v, (2024, 2025)))
    pr(f"  наживо: 2025 ← {lab(b24)}; 2026 ← {lab(b2425)}")
    m25 = (pd.to_datetime(TK, unit="s").year == 2025); m26 = (pd.to_datetime(TK, unit="s").year == 2026)
    live_p = np.where(m25, b24["pnl"], 0.0) + np.where(m26, b2425["pnl"], 0.0)
    LV = pd.concat([B0c, hrows(live_p)], ignore_index=True); LV = LV[~((LV.src == "ХЕДЖ") & (LV.u == 0))]
    st_l = yst(LV)
    pr("  НАЖИВО по роках (прибуток / падіння): " + " · ".join(f"{Y}: {st_l[Y][0]:+.0f} / {st_l[Y][1]:.0f} (база {base_[Y][0]:+.0f} / {base_[Y][1]:.0f})" for Y in (2025, 2026)))
    pr(f"  хедж наживо 2025–26: ${live_p.sum():+.0f}")
    show("0 як тепер у боті", B0c)
    show("НАЖИВО хедж 2025–26 (2024 без хеджу)", LV)
    show(f"весь період з {lab(b24)}", b24["d"])
    show(f"весь період з {lab(b2425)}", b2425["d"])
    # місяці, коли база в мінусі
    mb = B0c.groupby(pd.to_datetime(B0c.t_out, unit="s").dt.to_period("M")).u.sum(); neg = mb[mb < 0].index
    hm = pd.Series(b2425["pnl"]).groupby(pd.to_datetime(TK, unit="s").to_period("M")).sum()
    pr(f"  у {len(neg)} мінусових місяцях бази хедж ({lab(b2425)}) дав ${hm.reindex(neg).fillna(0).sum():+.0f}; в інших ${hm.drop(neg, errors='ignore').sum():+.0f}")
    pr(f"  кореляція днів: хедж ({lab(b2425)}) з базою: " +
       f"{pd.concat([B0c.groupby(B0c.t_out // 86400).u.sum(), pd.Series(b2425['pnl']).groupby(day_).sum()], axis=1).fillna(0).corr().iloc[0, 1]:+.2f}")
except Exception as exc:
    import traceback; pr("  ПОМИЛКА v53:", exc); traceback.print_exc()
