
# ---------- v46 ДРУГЕ КОЛО (11.12.2026) — записано ДО запуску ----------
# Нові ознаки ринку загалом і власного рахунку (усе лише з даних до входу):
#  F13 частка монет, що за 24 год виросли · F14 те саме за 7 днів · F15 розкид результатів монет за 24 год · F16 середня премія ф'ючерсів по ринку
#  F17 купівлі ринком по всіх монетах за 24 год · F18 скільки наших угод уже відкрито по цій монеті в той самий бік · F19 результат закритих угод рахунку за 24 год · F20 те саме за 72 год
# Режими правила (усе з 2024): S не брати найгіршу п'яту · H найгіршу п'яту з половинним ризиком · B найкращу ×1,5 · SB · HB.
# Вибір режиму — за 2025: прибуток мінус 2 × просадка 2025 року проти «як є». Перевірка — 2026, якого правило не бачило.
pr("\n=== v46 ДРУГЕ КОЛО ===")
try:
    hidx = CL.index.to_numpy()
    R24 = CL / CL.shift(24) - 1
    BR24 = (R24 > 0).sum(axis=1) / R24.notna().sum(axis=1).replace(0, np.nan); BR168 = (R7 > 0).sum(axis=1) / R7.notna().sum(axis=1).replace(0, np.nan)
    DISP = R24.std(axis=1)
    PM = pd.DataFrame({s: pd.Series(a[:, 1], index=a[:, 0].astype(int)) for s, a in PX.items()}).sort_index().mean(axis=1)
    TBf = pd.DataFrame({s: pd.Series(a[:, 4], index=a[:, 0].astype(int)) for s, a in KX.items()}).sort_index().reindex(CL.index)
    VOf = pd.DataFrame({s: pd.Series(a[:, 3] * a[:, 2], index=a[:, 0].astype(int)) for s, a in KX.items()}).sort_index().reindex(CL.index)
    TBq = pd.DataFrame({s: pd.Series(a[:, 4] * a[:, 2], index=a[:, 0].astype(int)) for s, a in KX.items()}).sort_index().reindex(CL.index)
    MT = TBq.sum(axis=1).rolling(24).sum() / VOf.sum(axis=1).rolling(24).sum()
    tl = ((B0.t_in.to_numpy() // 3600) * 3600 - 3600).astype(int)
    sd0 = B0.side.to_numpy()
    look = lambda S_: S_.reindex(tl).to_numpy()
    B0["F13"] = sd0 * (look(BR24) - 0.5); B0["F14"] = sd0 * (look(BR168) - 0.5); B0["F15"] = look(DISP)
    B0["F16"] = sd0 * look(PM.reindex(CL.index)); B0["F17"] = sd0 * (look(MT) - 0.5)
    f18, f19, f20 = [], [], []
    for n in range(len(B0)):
        f18.append(int(((sy_ == sy_[n]) & (sd_ == sd_[n]) & (ti_ < ti_[n]) & (to_ > ti_[n])).sum()))
        m = (to_ < ti_[n]) & (to_ >= ti_[n] - 86400); f19.append(un_[m].sum())
        m = (to_ < ti_[n]) & (to_ >= ti_[n] - 3 * 86400); f20.append(un_[m].sum())
    B0["F18"], B0["F19"], B0["F20"] = f18, f19, f20
    NAMES.update({"F13": "частка монет у плюсі за 24 год", "F14": "частка монет у плюсі за 7 днів", "F15": "розкид монет за 24 год", "F16": "середня премія ф'ючерсів ринку",
                  "F17": "купівлі ринком по всіх монетах", "F18": "наші відкриті по цій монеті в той бік", "F19": "результат рахунку за 24 год", "F20": "результат рахунку за 72 год"})
    def ydd(d_, y):
        o = d_[d_.yr == y].sort_values("t_out"); e = o.u.cumsum().to_numpy(); return (e - np.maximum.accumulate(np.r_[0, e])[1:]).min() if len(e) else 0.0
    bs = {y: (base_y[y], ydd(B0, y)) for y in (2024, 2025, 2026)}
    def score(d_, y): return (yrs(d_)[y] - bs[y][0]) + 2 * (ydd(d_, y) - bs[y][1])
    def rule2(d_, k, mode):
        tr = d_[(d_.yr == 2024) & d_[k].notna()]
        if len(tr) < 200 or tr[k].nunique() < 6: return None, None
        ed = np.unique(np.quantile(tr[k], [0.2, 0.4, 0.6, 0.8]))
        mb = tr.groupby(np.digitize(tr[k].to_numpy(), ed)).unit.mean(); allm = tr.unit.mean(); wb, bb_ = int(mb.idxmin()), int(mb.idxmax())
        sk = wb if ("S" in mode and mb.min() < 0) else None
        hf = wb if ("H" in mode and mb.min() < 0.5 * allm) else None
        bo = bb_ if ("B" in mode and mb.max() > 1.5 * max(allm, 0.01)) else None
        if sk is None and hf is None and bo is None: return None, mb
        return (ed, sk, hf, bo), mb
    def apply2(d_, k, ed, sk, hf, bo):
        b = np.where(d_[k].isna(), -1, np.digitize(d_[k].fillna(0).to_numpy(), ed))
        f = np.ones(len(d_))
        if hf is not None: f = np.where(b == hf, 0.5, f)
        if bo is not None: f = np.where(b == bo, 1.5, f)
        x = d_.copy(); nw = np.clip(x.w2 * f, 0, 1.5); nw = np.where(f < 1, x.w2 * f, nw); x["u"] = x.unit * nw; x["w2"] = nw
        if sk is not None: x = x[b != sk]
        return x
    passed = {}
    for k in list(NAMES):
        best = None
        for mode in ("S", "H", "B", "SB", "HB"):
            rr, mb = rule2(B0, k, mode)
            if rr is None: continue
            x = apply2(B0, k, *rr); sc = score(x, 2025)
            if best is None or sc > best[0]: best = (sc, mode, rr, x, mb)
        if best is None: pr(f"  {k} {NAMES[k]}: правила немає"); continue
        sc, mode, rr, x, mb = best; s26 = score(x, 2026)
        pr(f"  {k} {NAMES[k]} [{mode}] п'яті 2024: " + " ".join(f"{m_:+.1f}" for m_ in mb.to_numpy()) + f" · 2025 бал {sc:+.0f} · 2026 бал {s26:+.0f}{' ✅' if sc > 0 and s26 > 0 else (' ❌' if sc > 0 else '')}")
        if sc > 0:
            passed[k] = rr
            yy = {y: (yrs(x)[y] - bs[y][0], ydd(x, y) - bs[y][1]) for y in (2024, 2025, 2026)}
            pr("     " + " · ".join(f"{y}: прибуток {a:+.0f}, просадка {b:+.0f}" for y, (a, b) in yy.items()) + f" · {eqline(x)}")
    pr(f"  пройшли вибір 2025: {', '.join(passed) or 'жодна'}")
    if passed:
        x = B0.copy(); f = np.ones(len(x)); keep = np.ones(len(x), bool)
        for k, (ed, sk, hf, bo) in passed.items():
            b = np.where(x[k].isna(), -1, np.digitize(x[k].fillna(0).to_numpy(), ed))
            if sk is not None: keep &= b != sk
            if hf is not None: f = np.where(b == hf, np.minimum(f, 0.5), f)
            if bo is not None: f = np.where((b == bo) & (f >= 1), 1.5, f)
        nw = np.where(f < 1, x.w2 * f, np.minimum(x.w2 * f, 1.5)); x["u"] = x.unit * nw; x["w2"] = nw; x = x[keep]
        pr(f"  РАЗОМ (вибір 2025): {eqline(x)}"); pr("     " + " · ".join(f"{y}: прибуток {yrs(x)[y] - bs[y][0]:+.0f}, просадка {ydd(x, y) - bs[y][1]:+.0f}, у плюсі {100*(x[x.yr == y].u > 0).mean():.0f}%" for y in (2024, 2025, 2026)))
        ok26 = {k: v for k, v in passed.items()}
    # лише ті, що добрі і в 2025, і в 2026 (це вже вибір із підглядом у 2026 — для довідки)
except Exception as exc:
    import traceback; pr(f"  v46: помилка {type(exc).__name__}: {exc}"); traceback.print_exc()
pr("=== v46 КІНЕЦЬ ===")
